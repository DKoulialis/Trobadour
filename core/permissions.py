from typing import Any


def is_owner_or_admin(ctx: Any) -> bool:
    guild = ctx.guild
    author = ctx.author

    if guild is None:
        return False

    if author == guild.owner:
        return True

    permissions = getattr(author, "guild_permissions", None)

    if permissions is None:
        return False

    return bool(getattr(permissions, "administrator", False))


async def require_owner_or_admin(ctx: Any) -> bool:
    if not is_owner_or_admin(ctx):
        await ctx.respond(
            "Only the server owner or an administrator can use this command.",
            ephemeral=True,
        )
        return False

    return True