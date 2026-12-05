"""Unreal tool helpers and the generated public registration entry point."""


def register_all(mcp, bridge) -> None:
    from ._generated_server import register_all as register_generated

    register_generated(mcp, bridge)
