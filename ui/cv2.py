"""
Nebula Manager — Discord.py Components V2 (CV2) UI Toolkit.

All UI cards use Discord's sleek neutral gray box (Container with accent_color=None)
by default, with Sections, Thumbnails, Separators, TextDisplays, MediaGalleries,
and interactive ActionRows, enforcing Discord's 40-component limit and providing
a graceful Embed fallback on older discord.py versions.
"""

from __future__ import annotations

from typing import Any, Callable, Optional, Sequence
import discord
from discord import ui

CV2_SUPPORTED: bool = hasattr(ui, "LayoutView") and hasattr(ui, "Container")

NEBULA_GRAY = None          # Clean Discord gray-box container (default)
NEBULA_PRIMARY = None       # Unified gray-box aesthetic
NEBULA_SUCCESS = None
NEBULA_WARNING = None
NEBULA_ERROR = None
NEBULA_INFO = None
NEBULA_GOLD = None
NEBULA_DARK = None


def _truncate(text: str, limit: int = 1850) -> str:
    text = str(text or "")
    if len(text) <= limit:
        return text
    return text[: limit - 3] + "..."


def _resolve_color(color: Any) -> Optional[discord.Colour]:
    """Return None for the clean gray-box look unless a specific Colour/int is given."""
    if color is None:
        return None
    if isinstance(color, discord.Colour):
        return color
    if isinstance(color, int):
        return discord.Colour(color)
    return None


def _count_components(item: Any) -> int:
    """Count total nested components in a LayoutView / Container / Section / ActionRow."""
    count = 1
    children = getattr(item, "children", None)
    if children:
        for child in children:
            count += _count_components(child)
    accessory = getattr(item, "accessory", None)
    if accessory is not None:
        count += _count_components(accessory)
    return count


def build_cv2_text_card(
    text: str,
    *,
    accent_color: Any = None,
    footer: Optional[str] = None,
    buttons: Optional[Sequence[ui.Button]] = None,
    timeout: Optional[float] = 180,
) -> Any:
    """Wrap a plain-text response inside a sleek Components V2 gray-box container."""
    clean = _truncate(text, 1850)
    if not CV2_SUPPORTED:
        return clean

    layout = ui.LayoutView(timeout=timeout)
    container = ui.Container(accent_color=_resolve_color(accent_color))
    container.add_item(ui.TextDisplay(clean))
    if footer:
        container.add_item(ui.Separator())
        container.add_item(ui.TextDisplay(f"-# {footer}"))
    if buttons:
        container.add_item(ui.ActionRow(*buttons[:5]))
    layout.add_item(container)
    return layout


def build_cv2_card(
    title: str,
    description: str = "",
    *,
    fields: Optional[Sequence[tuple[str, str]]] = None,
    color: Any = None,
    thumbnail_url: Optional[str] = None,
    image_url: Optional[str] = None,
    footer: Optional[str] = None,
    buttons: Optional[Sequence[ui.Button]] = None,
    timeout: Optional[float] = 180,
) -> Any:
    """
    Build a Components V2 gray-box LayoutView card (or styled Embed if CV2 is unavailable).
    Respects Discord's 40-component limit per message.
    """
    resolved_color = _resolve_color(color)

    if not CV2_SUPPORTED:
        embed = discord.Embed(
            title=str(title)[:256] if title else None,
            description=_truncate(description, 4000) if description else None,
            colour=resolved_color or discord.Colour(0x2B2D31),
        )
        if fields:
            for fname, fval in fields[:25]:
                embed.add_field(
                    name=str(fname)[:256] or "\u200b",
                    value=_truncate(str(fval), 1024) or "\u200b",
                    inline=False,
                )
        if thumbnail_url:
            embed.set_thumbnail(url=thumbnail_url)
        if image_url:
            embed.set_image(url=image_url)
        embed.set_footer(text=footer or "Nebula Manager")
        return embed

    layout = ui.LayoutView(timeout=timeout)
    container = ui.Container(accent_color=resolved_color)

    header_md = f"### {title}" if title else ""
    body_md = _truncate(description, 1800) if description else ""

    if thumbnail_url:
        sec_text = "\n\n".join(p for p in (header_md, body_md) if p) or "\u200b"
        section = ui.Section(accessory=ui.Thumbnail(media=thumbnail_url))
        section.add_item(ui.TextDisplay(_truncate(sec_text, 1900)))
        container.add_item(section)
    else:
        if header_md:
            container.add_item(ui.TextDisplay(_truncate(header_md, 1900)))
        if header_md and (body_md or fields):
            container.add_item(ui.Separator())
        if body_md:
            container.add_item(ui.TextDisplay(body_md))

    if fields:
        reserved = 3 + (2 if image_url else 0) + (1 + len(buttons) if buttons else 0)
        budget = 40 - _count_components(container) - reserved - 1
        chunk_lines: list[str] = []
        for fname, fval in fields:
            entry = f"**{fname}**\n{fval}"
            if budget > 2 and len(fields) <= 8:
                container.add_item(ui.TextDisplay(_truncate(entry, 1900)))
                budget -= 1
            else:
                chunk_lines.append(entry)
        if chunk_lines:
            joined = "\n\n".join(chunk_lines)
            for i in range(0, len(joined), 1850):
                if _count_components(container) < 35:
                    container.add_item(ui.TextDisplay(joined[i : i + 1850]))

    if image_url and _count_components(container) < 36:
        container.add_item(ui.Separator())
        container.add_item(ui.MediaGallery(discord.MediaGalleryItem(media=image_url)))

    footer_text = footer or "Nebula Manager"
    if _count_components(container) < 38:
        container.add_item(ui.Separator())
        container.add_item(ui.TextDisplay(f"-# {footer_text}"))

    if buttons and _count_components(container) + 1 + len(buttons) <= 39:
        container.add_item(ui.ActionRow(*buttons[:5]))

    layout.add_item(container)
    return layout


def embed_to_layout(
    embed: discord.Embed,
    *,
    buttons: Optional[Sequence[ui.Button]] = None,
    accent_color: Any = None,
    timeout: Optional[float] = 180,
) -> Any:
    """
    Convert any traditional discord.Embed into a sleek gray-box Components V2 LayoutView.
    """
    if not CV2_SUPPORTED:
        return embed

    title_parts = []
    if embed.author and embed.author.name:
        title_parts.append(f"-# {embed.author.name}")
    if embed.title:
        title_parts.append(f"### {embed.title}")
    header_md = "\n".join(title_parts)

    desc_md = _truncate(embed.description or "", 1850)
    thumb_url = embed.thumbnail.url if embed.thumbnail and embed.thumbnail.url else None
    img_url = embed.image.url if embed.image and embed.image.url else None
    footer_txt = embed.footer.text if embed.footer and embed.footer.text else "Nebula Manager"

    layout = ui.LayoutView(timeout=timeout)
    container = ui.Container(accent_color=_resolve_color(accent_color))

    if thumb_url:
        top_text = "\n\n".join(p for p in (header_md, desc_md) if p) or "\u200b"
        section = ui.Section(accessory=ui.Thumbnail(media=thumb_url))
        section.add_item(ui.TextDisplay(_truncate(top_text, 1900)))
        container.add_item(section)
    else:
        if header_md:
            container.add_item(ui.TextDisplay(_truncate(header_md, 1900)))
        if header_md and (desc_md or embed.fields):
            container.add_item(ui.Separator())
        if desc_md:
            container.add_item(ui.TextDisplay(desc_md))

    if embed.fields:
        field_blocks = [f"**{f.name}**\n{f.value}" for f in embed.fields]
        if len(field_blocks) <= 6 and _count_components(container) + len(field_blocks) < 32:
            for block in field_blocks:
                container.add_item(ui.TextDisplay(_truncate(block, 1900)))
        else:
            merged = "\n\n".join(field_blocks)
            for i in range(0, len(merged), 1850):
                if _count_components(container) < 34:
                    container.add_item(ui.TextDisplay(merged[i : i + 1850]))

    if img_url and _count_components(container) < 36:
        container.add_item(ui.Separator())
        container.add_item(ui.MediaGallery(discord.MediaGalleryItem(media=img_url)))

    if _count_components(container) < 38:
        container.add_item(ui.Separator())
        container.add_item(ui.TextDisplay(f"-# {footer_txt}"))

    if buttons and _count_components(container) + 1 + len(buttons) <= 39:
        container.add_item(ui.ActionRow(*buttons[:5]))

    layout.add_item(container)
    return layout


async def send_cv2(
    target: Any,
    *,
    title: str = "",
    description: str = "",
    embed: Optional[discord.Embed] = None,
    fields: Optional[Sequence[tuple[str, str]]] = None,
    color: Any = None,
    thumbnail_url: Optional[str] = None,
    image_url: Optional[str] = None,
    footer: Optional[str] = None,
    ephemeral: bool = False,
    mention_author: bool = False,
    file: Optional[discord.File] = None,
    view: Optional[Any] = None,
) -> Any:
    """
    Unified sender for Context, Interaction, or Messageable channels.
    Renders Components V2 gray-box LayoutView when CV2_SUPPORTED is True,
    or falls back to Embed on older discord.py.
    """
    if view is not None:
        payload_kwargs: dict[str, Any] = {"view": view}
        if not CV2_SUPPORTED and embed is not None:
            payload_kwargs["embed"] = embed
    elif embed is not None:
        if CV2_SUPPORTED:
            payload_kwargs = {"view": embed_to_layout(embed)}
        else:
            payload_kwargs = {"embed": embed}
    else:
        built = build_cv2_card(
            title=title,
            description=description,
            fields=fields,
            color=color,
            thumbnail_url=thumbnail_url,
            image_url=image_url,
            footer=footer,
        )
        if CV2_SUPPORTED:
            payload_kwargs = {"view": built}
        else:
            payload_kwargs = {"embed": built}

    if file is not None:
        payload_kwargs["file"] = file

    if isinstance(target, discord.Interaction):
        if target.response.is_done():
            return await target.followup.send(ephemeral=ephemeral, **payload_kwargs)
        return await target.response.send_message(ephemeral=ephemeral, **payload_kwargs)

    if hasattr(target, "reply") and hasattr(target, "interaction"):
        if getattr(target, "interaction", None) is not None and ephemeral:
            return await target.send(ephemeral=True, **payload_kwargs)
        return await target.reply(mention_author=mention_author, **payload_kwargs)

    return await target.send(**payload_kwargs)


if CV2_SUPPORTED:
    class NebulaPaginatedCV2View(ui.LayoutView):
        """Interactive Components V2 gray-box paginated container."""

        def __init__(
            self,
            owner_id: int,
            pages: list[tuple[str, str]],
            *,
            color: Any = None,
            thumbnail_url: Optional[str] = None,
            footer_prefix: str = "Nebula Manager",
            timeout: float = 180,
        ):
            super().__init__(timeout=timeout)
            self.owner_id = owner_id
            self.pages = pages or [("Empty", "No items to display.")]
            self.color = _resolve_color(color)
            self.thumbnail_url = thumbnail_url
            self.footer_prefix = footer_prefix
            self.index = 0
            self._render()

        def _render(self) -> None:
            self.clear_items()
            title, body = self.pages[self.index]
            container = ui.Container(accent_color=self.color)
            if self.thumbnail_url:
                sec = ui.Section(accessory=ui.Thumbnail(media=self.thumbnail_url))
                sec.add_item(ui.TextDisplay(f"### {title}\n\n{_truncate(body, 1750)}"))
                container.add_item(sec)
            else:
                container.add_item(ui.TextDisplay(f"### {title}"))
                container.add_item(ui.Separator())
                container.add_item(ui.TextDisplay(_truncate(body, 1850)))

            container.add_item(ui.Separator())
            container.add_item(
                ui.TextDisplay(
                    f"-# {self.footer_prefix} • Page {self.index + 1}/{len(self.pages)}"
                )
            )
            prev_btn = ui.Button(
                label="Prev",
                emoji="◀️",
                style=discord.ButtonStyle.secondary,
                disabled=self.index <= 0,
            )
            next_btn = ui.Button(
                label="Next",
                emoji="▶️",
                style=discord.ButtonStyle.secondary,
                disabled=self.index >= len(self.pages) - 1,
            )
            close_btn = ui.Button(
                label="Close",
                emoji="✖️",
                style=discord.ButtonStyle.danger,
            )
            prev_btn.callback = self._on_prev
            next_btn.callback = self._on_next
            close_btn.callback = self._on_close
            container.add_item(ui.ActionRow(prev_btn, next_btn, close_btn))
            self.add_item(container)

        async def interaction_check(self, interaction: discord.Interaction) -> bool:
            if interaction.user.id != self.owner_id:
                await send_cv2(
                    interaction,
                    title="Access Denied",
                    description="Only the command author can use these controls.",
                    ephemeral=True,
                )
                return False
            return True

        async def _on_prev(self, interaction: discord.Interaction) -> None:
            self.index = max(0, self.index - 1)
            self._render()
            await interaction.response.edit_message(view=self)

        async def _on_next(self, interaction: discord.Interaction) -> None:
            self.index = min(len(self.pages) - 1, self.index + 1)
            self._render()
            await interaction.response.edit_message(view=self)

        async def _on_close(self, interaction: discord.Interaction) -> None:
            await interaction.message.delete()

    class NebulaModularHelpView(ui.LayoutView):
        """
        Clean, modular Components V2 Help Menu inside a gray box.
        Default view shows a simple, premium overview + category selector dropdown.
        """

        def __init__(
            self,
            owner_id: int,
            *,
            prefix: str,
            categories: list[tuple[str, list[dict[str, Any]]]],
            total_count: int,
            bot_name: str = "Nebula Manager",
            thumbnail_url: Optional[str] = None,
            timeout: float = 240,
        ):
            super().__init__(timeout=timeout)
            self.owner_id = owner_id
            self.prefix = prefix
            self.categories = categories
            self.total_count = total_count
            self.bot_name = bot_name
            self.thumbnail_url = thumbnail_url
            self.selected_category: Optional[str] = None  # None = Home Overview, "__ALL__" = All
            self.page = 0
            self._render()

        def _get_pages_for_selection(self) -> list[tuple[str, list[dict[str, Any]]]]:
            if self.selected_category == "__ALL__":
                all_items = [it for _, items in self.categories for it in items]
                all_items.sort(key=lambda x: x["name"].casefold())
                per_page = 12
                return [
                    ("📚 All Commands", all_items[i : i + per_page])
                    for i in range(0, len(all_items), per_page)
                ] or [("📚 All Commands", [])]

            for label, items in self.categories:
                if label == self.selected_category:
                    per_page = 10
                    return [
                        (label, items[i : i + per_page])
                        for i in range(0, len(items), per_page)
                    ] or [(label, [])]
            return []

        def _render(self) -> None:
            self.clear_items()
            container = ui.Container(accent_color=None)

            if self.selected_category is None:
                # Normal, simple, premium Home Overview
                intro = (
                    f"### {self.bot_name} • Help Menu\n"
                    f"Prefix: `{self.prefix}`  •  Commands: `{self.total_count}`\n\n"
                    f"Select a category from the dropdown below to view commands, "
                    f"or run `{self.prefix}help <command>` for detailed usage."
                )
                if self.thumbnail_url:
                    sec = ui.Section(accessory=ui.Thumbnail(media=self.thumbnail_url))
                    sec.add_item(ui.TextDisplay(intro))
                    container.add_item(sec)
                else:
                    container.add_item(ui.TextDisplay(intro))

                container.add_item(ui.Separator())
                cat_lines = [
                    f"• **{label}** — `{len(items)}` commands"
                    for label, items in self.categories
                ]
                container.add_item(ui.TextDisplay(_truncate("\n".join(cat_lines), 1850)))
                total_pages = 1
            else:
                pages = self._get_pages_for_selection()
                total_pages = len(pages)
                self.page = max(0, min(self.page, total_pages - 1))
                heading, items = pages[self.page]
                lines = []
                for item in items:
                    cname = item["name"].lstrip("$")
                    desc = (item.get("description") or "").replace("\n", " ").strip()
                    if len(desc) > 90:
                        desc = desc[:87] + "..."
                    lines.append(f"• `{self.prefix}{cname}` — {desc or 'No description.'}")
                body = "\n".join(lines) if lines else "No commands in this category."

                if self.thumbnail_url:
                    sec = ui.Section(accessory=ui.Thumbnail(media=self.thumbnail_url))
                    sec.add_item(ui.TextDisplay(f"### {heading}\n\n{_truncate(body, 1750)}"))
                    container.add_item(sec)
                else:
                    container.add_item(ui.TextDisplay(f"### {heading}"))
                    container.add_item(ui.Separator())
                    container.add_item(ui.TextDisplay(_truncate(body, 1850)))

            container.add_item(ui.Separator())
            footer_txt = (
                f"-# {self.bot_name} • {self.total_count} Commands"
                if self.selected_category is None
                else f"-# {self.bot_name} • Page {self.page + 1}/{total_pages}"
            )
            container.add_item(ui.TextDisplay(footer_txt))

            # Category Select Dropdown (max 25 options)
            options = [
                discord.SelectOption(
                    label="Home Overview",
                    value="__HOME__",
                    emoji="🏠",
                    description="Return to the main help overview",
                    default=(self.selected_category is None),
                ),
                discord.SelectOption(
                    label=f"All Commands ({self.total_count})",
                    value="__ALL__",
                    emoji="📚",
                    description="Browse every command alphabetically",
                    default=(self.selected_category == "__ALL__"),
                ),
            ]
            for label, items in self.categories[:23]:
                short_label = label[:90]
                options.append(
                    discord.SelectOption(
                        label=short_label,
                        value=label[:100],
                        description=f"{len(items)} commands",
                        default=(self.selected_category == label),
                    )
                )

            select = ui.Select(
                placeholder="Choose a command category...",
                options=options,
                min_values=1,
                max_values=1,
            )
            select.callback = self._on_select
            container.add_item(ui.ActionRow(select))

            # Navigation Buttons
            is_home = self.selected_category is None
            prev_btn = ui.Button(
                label="Prev",
                emoji="◀️",
                style=discord.ButtonStyle.secondary,
                disabled=is_home or self.page <= 0,
            )
            home_btn = ui.Button(
                label="Home",
                emoji="🏠",
                style=discord.ButtonStyle.secondary,
                disabled=is_home,
            )
            next_btn = ui.Button(
                label="Next",
                emoji="▶️",
                style=discord.ButtonStyle.secondary,
                disabled=is_home or self.page >= total_pages - 1,
            )
            close_btn = ui.Button(
                label="Close",
                emoji="✖️",
                style=discord.ButtonStyle.danger,
            )
            prev_btn.callback = self._on_prev
            home_btn.callback = self._on_home
            next_btn.callback = self._on_next
            close_btn.callback = self._on_close
            container.add_item(ui.ActionRow(prev_btn, home_btn, next_btn, close_btn))

            self.add_item(container)

        async def interaction_check(self, interaction: discord.Interaction) -> bool:
            if interaction.user.id != self.owner_id:
                await send_cv2(
                    interaction,
                    title="Access Denied",
                    description="Only the person who ran `$help` can use this menu.",
                    ephemeral=True,
                )
                return False
            return True

        async def _on_select(self, interaction: discord.Interaction) -> None:
            val = interaction.data["values"][0]
            self.selected_category = None if val == "__HOME__" else val
            self.page = 0
            self._render()
            await interaction.response.edit_message(view=self)

        async def _on_home(self, interaction: discord.Interaction) -> None:
            self.selected_category = None
            self.page = 0
            self._render()
            await interaction.response.edit_message(view=self)

        async def _on_prev(self, interaction: discord.Interaction) -> None:
            self.page = max(0, self.page - 1)
            self._render()
            await interaction.response.edit_message(view=self)

        async def _on_next(self, interaction: discord.Interaction) -> None:
            self.page += 1
            self._render()
            await interaction.response.edit_message(view=self)

        async def _on_close(self, interaction: discord.Interaction) -> None:
            await interaction.message.delete()

    class NebulaConfirmCV2View(ui.LayoutView):
        """Interactive Components V2 gray-box confirmation card."""

        def __init__(
            self,
            owner_id: int,
            title: str,
            description: str,
            on_confirm: Callable[[discord.Interaction], Any],
            *,
            color: Any = None,
            timeout: float = 60,
        ):
            super().__init__(timeout=timeout)
            self.owner_id = owner_id
            self._on_confirm_cb = on_confirm
            container = ui.Container(accent_color=_resolve_color(color))
            container.add_item(ui.TextDisplay(f"### {title}"))
            container.add_item(ui.Separator())
            container.add_item(ui.TextDisplay(_truncate(description, 1850)))
            container.add_item(ui.Separator())
            confirm_btn = ui.Button(label="Confirm", style=discord.ButtonStyle.success, emoji="✅")
            cancel_btn = ui.Button(label="Cancel", style=discord.ButtonStyle.danger, emoji="✖️")
            confirm_btn.callback = self._confirm
            cancel_btn.callback = self._cancel
            container.add_item(ui.ActionRow(confirm_btn, cancel_btn))
            self.add_item(container)

        async def interaction_check(self, interaction: discord.Interaction) -> bool:
            if interaction.user.id != self.owner_id:
                await send_cv2(
                    interaction,
                    title="Not Allowed",
                    description="Only the command author can confirm this action.",
                    ephemeral=True,
                )
                return False
            return True

        async def _confirm(self, interaction: discord.Interaction) -> None:
            await self._on_confirm_cb(interaction)

        async def _cancel(self, interaction: discord.Interaction) -> None:
            cancelled = build_cv2_card(
                "Action Cancelled",
                "No changes were made.",
            )
            await interaction.response.edit_message(view=cancelled)
else:
    class NebulaPaginatedCV2View(ui.View):
        def __init__(self, owner_id: int, pages: list[tuple[str, str]], **kwargs):
            super().__init__(timeout=180)
            self.owner_id = owner_id
            self.pages = pages or [("Empty", "No items.")]
            self.index = 0

    class NebulaModularHelpView(ui.View):
        def __init__(self, owner_id: int, **kwargs):
            super().__init__(timeout=240)
            self.owner_id = owner_id

    class NebulaConfirmCV2View(ui.View):
        def __init__(self, owner_id: int, title: str, description: str, on_confirm: Any, **kwargs):
            super().__init__(timeout=60)
            self.owner_id = owner_id
            self._on_confirm_cb = on_confirm
