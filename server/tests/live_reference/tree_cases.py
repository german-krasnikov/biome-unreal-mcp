"""Check the bounded actor tree against IDs produced by the editor fixture."""
import json
from pathlib import Path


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
    await send('rename_actor', label='TreeFixtureRename', new_label='TreeFixtureEdited')
    try:
        stale = await bridge.send('get_scene_tree', dict(root_id=root_id, format='json',
                                  children_only=True, max_nodes=3, cursor=first_cursor))
        assert not stale['ok'] and 'stale_cursor' in stale['err'], stale
        assert 'TreeFixtureEdited' in await send('get_actor', label='TreeFixtureEdited')
    finally:
        await send('rename_actor', label='TreeFixtureEdited', new_label='TreeFixtureRename')
    assert 'TreeFixtureRename' in await send('get_actor', label='TreeFixtureRename')
    print('tree: 11 fixture GUIDs, 4 pages, repeated labels, depth, width, stale cursor and restore verified', flush=True)
