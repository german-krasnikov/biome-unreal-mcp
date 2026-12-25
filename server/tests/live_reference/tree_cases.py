"""Check the bounded actor tree against IDs produced by the editor fixture."""
import json
from pathlib import Path

from fastmcp import Client

from unreal_mcp import server


async def check_tree(bridge, project: Path) -> None:
    async def send(name, **args):
        response = await bridge.send(name, args)
        assert response['ok'], response
        return response['data']

    await send('execute_console_cmd', cmd='TreeFixture.Create')
    root_id, *expected = (project / 'Saved/tree-fixture-ids.txt').read_text(encoding='utf-8-sig').splitlines()
    assert len(set(expected)) == len(expected) == 11

    async def tree(**args):
        return json.loads(await send('get_scene_tree', root_id=root_id, format='json', max_nodes=3, **args))

    tree_view = await tree(depth=1)
    assert len(tree_view['objects']) == 3 and tree_view['objects'][0]['id'] == root_id
    assert tree_view['truncated'] and 'max_nodes' in tree_view['tree_limits']['reasons']
    shallow = await tree(depth=0)
    assert [r['id'] for r in shallow['objects']] == [root_id]
    assert 'depth' in shallow['tree_limits']['reasons']
    rows = []
    page = await tree(children_only=True)
    first_cursor = page['next_cursor']
    while True:
        assert len(page['nodes']) <= 3
        rows.extend(page['nodes'])
        if not page['truncated']:
            break
        assert len(rows) < len(expected)
        page = await tree(children_only=True, cursor=page['next_cursor'])
    assert sorted(row['id'] for row in rows) == sorted(expected)
    assert sum(row['name'] == 'Twin' for row in rows) == 10
    for row in rows[:2]:
        addressed = json.loads(await send('get_scene_tree', root_id=row['id'], format='json', depth=0))
        assert addressed['objects'][0]['id'] == row['id']
    target, peer = [row['id'] for row in rows if row['name'] == 'Twin'][:2]
    assert target != peer

    async def name(actor_id: str) -> str:
        report = await send('get_scene_tree', root_id=actor_id, format='json', depth=0)
        return json.loads(report)['objects'][0]['name']

    async with Client(server.mcp) as client:
        ambiguous = await client.call_tool(
            'rename_node', {'label': 'Twin', 'new_label': 'Bad'}, raise_on_error=False,
        )
        observed = {actor_id: await name(actor_id) for actor_id in expected if actor_id != expected[-1]}
        try:
            assert ambiguous.is_error and "GUID" in ambiguous.content[0].text, (ambiguous, observed)
            assert set(observed.values()) == {'Twin'}, observed
        finally:
            for actor_id, label in observed.items():
                if label != 'Twin':
                    await client.call_tool('rename_node', {'actor_id': actor_id, 'new_label': 'Twin'})
        # A legacy UUID-shaped label must never become an ID lookup for writes.
        decoy = await client.call_tool('rename_node', {'actor_id': peer, 'new_label': target})
        assert not decoy.is_error
        conflict = await client.call_tool(
            'rename_node', {'actor_id': target, 'label': target, 'new_label': 'Bad'}, raise_on_error=False,
        )
        assert conflict.is_error and "exactly one" in conflict.content[0].text
        assert await name(target) == 'Twin' and await name(peer) == target
        by_label = await client.call_tool('rename_node', {'label': target, 'new_label': 'Twin'})
        assert not by_label.is_error
        assert await name(target) == await name(peer) == 'Twin'
        # The temporary label changes above were restored, so the first cursor is valid again.
        await tree(children_only=True, cursor=first_cursor)
        changed = await client.call_tool('rename_node', {'actor_id': target, 'new_label': 'TreeFixtureEdited'})
        assert not changed.is_error
        try:
            stale = await bridge.send('get_scene_tree', dict(root_id=root_id, format='json',
                                      children_only=True, max_nodes=3, cursor=first_cursor))
            assert not stale['ok'] and 'stale_cursor' in stale['err'], stale
            assert await name(target) == 'TreeFixtureEdited'
            assert await name(peer) == 'Twin'
        finally:
            restored = await client.call_tool('rename_node', {'actor_id': target, 'new_label': 'Twin'})
            assert not restored.is_error
        assert await name(target) == await name(peer) == 'Twin'

        await send('execute_console_cmd', cmd='TreeFixture.CreateLegacyRows')
        unbounded = await client.call_tool('get_scene_tree', {'format': 'legacy'})
        assert unbounded.content[0].text.count('Label:') > 50
        bounded = await client.call_tool('get_scene_tree', {'format': 'legacy', 'max_nodes': 50})
        assert bounded.structured_content['count'] == 50 and bounded.structured_content['truncated']
        assert len(bounded.structured_content['text'].splitlines()) == 50
    print(
        'tree: 11 fixture GUIDs, 4 pages, duplicate-label rename by GUID, '
        'stale cursor and explicit max_nodes=50 verified', flush=True,
    )
