from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

import flet as ft

from cipher_app.core import (
    MappingError,
    default_mapping,
    encode,
    decode,
    is_single_character,
    validate_mapping,
)
from cipher_app.storage import (
    load_all,
    save_all,
    export_layout,
    parse_import,
)


APP_NAME = "Code Talk"


def main(page: ft.Page):
    page.title = APP_NAME
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.bgcolor = "#F5F7FC"
    page.window_min_width = 360
    page.window_min_height = 620

    # The bundled font is optional: setup_font.sh copies Vazirmatn into this path.
    font_file = Path(__file__).parent / "assets" / "fonts" / "Vazirmatn-Regular.ttf"
    if font_file.exists():
        page.fonts = {"Vazirmatn": "fonts/Vazirmatn-Regular.ttf"}
        page.theme = ft.Theme(font_family="Vazirmatn")
    else:
        # Keep the app usable even before the optional font setup step.
        page.theme = ft.Theme(font_family="Vazirmatn")

    layouts = load_all()
    active_id = next(iter(layouts))
    current_tab = "home"
    view_mode = "normal"  # normal | editor; editor_id=None means create mode
    editor_id: str | None = None
    editor_mapping: dict[str, str] = {}
    editor_name = ""

    file_picker = ft.FilePicker()
    page.overlay.append(file_picker)

    def notify(message: str, error: bool = False):
        """Show short feedback; errors are also actionable dialogs."""
        page.snack_bar = ft.SnackBar(
            content=ft.Text(message),
            bgcolor=ft.Colors.RED_700 if error else ft.Colors.GREEN_700,
            action="Dismiss",
        )
        page.snack_bar.open = True
        page.update()

    def show_error(title: str, message: str):
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text(title),
            content=ft.Text(message, selectable=True),
            actions=[ft.TextButton("OK", on_click=lambda e: page.close(dialog))],
        )
        page.open(dialog)

    def report_error(title: str, ex: Exception):
        message = str(ex).strip() or ex.__class__.__name__
        show_error(title, message)
        notify(message, error=True)

    def persist():
        save_all(layouts)

    def active_layout():
        return layouts[active_id]

    def safe_copy(value: str):
        if not value:
            notify("There is nothing to copy.", error=True)
            return
        try:
            page.set_clipboard(value)
            notify("Copied to clipboard.")
        except Exception as ex:
            report_error("Clipboard error", ex)

    def home_view():
        layout = active_layout()
        layout_label = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.LAYERS_OUTLINED, size=17, color=ft.Colors.BLUE_700),
                    ft.Text(f"Active layout: {layout['name']}", color=ft.Colors.BLUE_700, size=13),
                ],
                spacing=7,
            ),
            bgcolor="#EAF0FF",
            border_radius=20,
            padding=ft.padding.symmetric(horizontal=12, vertical=8),
        )

        def make_text_field(label: str, hint: str, read_only: bool = False):
            return ft.TextField(
                label=label,
                hint_text=hint,
                multiline=True,
                min_lines=4,
                max_lines=8,
                read_only=read_only,
                text_align=ft.TextAlign.RIGHT,
                border_radius=12,
                expand=False,
            )

        encode_input = make_text_field("Readable text", "Type or paste text to encode...")
        encode_output = make_text_field("Encoded result", "Your encoded text will appear here...", True)
        decode_input = make_text_field("Encoded text", "Paste encoded text here...")
        decode_output = make_text_field("Decoded result", "Your decoded text will appear here...", True)

        def do_encode(e):
            try:
                source = encode_input.value or ""
                if not source.strip():
                    raise ValueError("Enter some text before encoding.")
                encode_output.value = encode(source, layout["mapping"])
                page.update()
                notify("Text encoded successfully.")
            except Exception as ex:
                report_error("Could not encode text", ex)

        def do_decode(e):
            try:
                source = decode_input.value or ""
                if not source.strip():
                    raise ValueError("Enter some text before decoding.")
                decode_output.value = decode(source, layout["mapping"])
                page.update()
                notify("Text decoded successfully.")
            except Exception as ex:
                report_error("Could not decode text", ex)

        def panel(title: str, description: str, input_field, output_field, action, action_label: str):
            return ft.Container(
                content=ft.Column(
                    [
                        ft.Text(title, size=19, weight=ft.FontWeight.BOLD),
                        ft.Text(description, size=12, color=ft.Colors.GREY_700),
                        input_field,
                        ft.Row(
                            [
                                ft.FilledButton(action_label, icon=ft.Icons.AUTO_FIX_HIGH, on_click=action),
                                ft.OutlinedButton(
                                    "Copy result",
                                    icon=ft.Icons.CONTENT_COPY,
                                    on_click=lambda e: safe_copy(output_field.value or ""),
                                ),
                                ft.TextButton(
                                    "Clear",
                                    icon=ft.Icons.CLEAR,
                                    on_click=lambda e: clear_fields(input_field, output_field),
                                ),
                            ],
                            wrap=True,
                            spacing=8,
                        ),
                        output_field,
                    ],
                    spacing=12,
                ),
                padding=18,
                bgcolor=ft.Colors.WHITE,
                border=ft.border.all(1, "#E4E8F1"),
                border_radius=18,
                shadow=ft.BoxShadow(
                    blur_radius=14,
                    spread_radius=0,
                    color="#120F172A",
                    offset=ft.Offset(0, 4),
                ),
                animate=ft.Animation(220, ft.AnimationCurve.EASE_OUT),
                expand=True,
            )

        def clear_fields(input_field, output_field):
            input_field.value = ""
            output_field.value = ""
            page.update()

        return ft.Column(
            [
                ft.Text("Home", size=28, weight=ft.FontWeight.BOLD, color="#17213B"),
                ft.Text("Your words. Your symbols. Your language.", size=13, color=ft.Colors.GREY_700),
                layout_label,
                ft.ResponsiveRow(
                    [
                        ft.Container(
                            content=panel(
                                "Encode", "Convert readable text using the active layout.",
                                encode_input, encode_output, do_encode, "Encode",
                            ),
                            col={"xs": 12, "md": 6},
                        ),
                        ft.Container(
                            content=panel(
                                "Decode", "Convert symbols back using the active layout.",
                                decode_input, decode_output, do_decode, "Decode",
                            ),
                            col={"xs": 12, "md": 6},
                        ),
                    ],
                    spacing=14,
                    run_spacing=14,
                ),
                ft.Container(
                    content=ft.Text(
                        "Code Talk uses character substitution. It is not secure encryption.",
                        size=12,
                        color=ft.Colors.GREY_700,
                    ),
                    padding=ft.padding.only(top=4),
                ),
            ],
            spacing=16,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def open_editor(layout_id: str | None):
        nonlocal editor_id, editor_mapping, editor_name, view_mode
        view_mode = "editor"
        editor_id = layout_id
        if layout_id is None:
            editor_name = "New Layout"
            editor_mapping = default_mapping()
        else:
            editor_name = layouts[layout_id]["name"]
            editor_mapping = dict(layouts[layout_id]["mapping"])
        render()

    def layouts_view():
        cards = []
        for lid, item in list(layouts.items()):
            is_active = lid == active_id

            def activate(e, layout_id=lid):
                nonlocal active_id
                active_id = layout_id
                render()
                notify(f"{layouts[layout_id]['name']} is now active.")

            def edit(e, layout_id=lid):
                open_editor(layout_id)

            def export(e, layout_id=lid):
                export_to_file(layout_id)

            def duplicate(e, layout_id=lid):
                try:
                    original = layouts[layout_id]
                    new_id = uuid.uuid4().hex[:12]
                    layouts[new_id] = {
                        "id": new_id,
                        "name": f"{original['name']} Copy",
                        "mapping": dict(original["mapping"]),
                        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    }
                    persist()
                    render()
                    notify("Layout duplicated.")
                except Exception as ex:
                    report_error("Could not duplicate layout", ex)

            def delete(e, layout_id=lid):
                if len(layouts) <= 1:
                    show_error("Cannot delete layout", "You must keep at least one layout.")
                    return
                dialog = ft.AlertDialog(
                    modal=True,
                    title=ft.Text("Delete layout?"),
                    content=ft.Text(f"Delete ‘{layouts[layout_id]['name']}’? This cannot be undone."),
                )

                def confirm_delete(ev):
                    nonlocal active_id
                    try:
                        page.close(dialog)
                        layouts.pop(layout_id, None)
                        if active_id == layout_id:
                            active_id = next(iter(layouts))
                        persist()
                        render()
                        notify("Layout deleted.")
                    except Exception as ex:
                        report_error("Could not delete layout", ex)

                dialog.actions = [
                    ft.TextButton("Cancel", on_click=lambda ev: page.close(dialog)),
                    ft.TextButton("Delete", on_click=confirm_delete),
                ]
                page.open(dialog)

            menu = ft.PopupMenuButton(
                items=[
                    ft.PopupMenuItem(text="Edit", icon=ft.Icons.EDIT, on_click=edit),
                    ft.PopupMenuItem(text="Export JSON", icon=ft.Icons.DOWNLOAD, on_click=export),
                    ft.PopupMenuItem(text="Duplicate", icon=ft.Icons.CONTENT_COPY, on_click=duplicate),
                    ft.PopupMenuItem(text="Delete", icon=ft.Icons.DELETE_OUTLINE, on_click=delete),
                ]
            )
            cards.append(
                ft.Container(
                    content=ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Row(
                                        [
                                            ft.Text(item["name"], weight=ft.FontWeight.BOLD, size=16),
                                            ft.Container(
                                                content=ft.Text("ACTIVE", size=10, color=ft.Colors.WHITE),
                                                bgcolor=ft.Colors.GREEN_700,
                                                padding=ft.padding.symmetric(horizontal=8, vertical=4),
                                                border_radius=20,
                                                visible=is_active,
                                            ),
                                        ],
                                        wrap=True,
                                    ),
                                    ft.Text(f"{len(item['mapping'])} character mappings", size=12, color=ft.Colors.GREY_700),
                                ],
                                spacing=5,
                                expand=True,
                            ),
                            ft.OutlinedButton("Use", on_click=activate, disabled=is_active),
                            menu,
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=16,
                    bgcolor=ft.Colors.WHITE,
                    border=ft.border.all(1, "#E5E9F2"),
                    border_radius=16,
                    shadow=ft.BoxShadow(
                        blur_radius=10,
                        color="#100F172A",
                        offset=ft.Offset(0, 3),
                    ),
                    animate=ft.Animation(200, ft.AnimationCurve.EASE_OUT),
                )
            )

        return ft.Column(
            [
                ft.Text("Layouts", size=28, weight=ft.FontWeight.BOLD),
                ft.Text("Create and manage your personal substitution alphabets.", color=ft.Colors.GREY_700),
                ft.ResponsiveRow(
                    [
                        ft.Container(
                            content=ft.FilledButton(
                                "Add New Layout", icon=ft.Icons.ADD,
                                on_click=lambda e: open_editor(None),
                            ),
                            col={"xs": 12, "sm": 6},
                        ),
                        ft.Container(
                            content=ft.OutlinedButton(
                                "Import JSON", icon=ft.Icons.UPLOAD_FILE,
                                on_click=import_from_file,
                            ),
                            col={"xs": 12, "sm": 6},
                        ),
                    ],
                    spacing=10,
                ),
                *cards,
            ],
            spacing=14,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def editor_view():
        # The layout editor is intentionally left-to-right. RTL is reserved for Home text fields.
        name_field = ft.TextField(
            label="Layout name", value=editor_name, border_radius=10,
            text_align=ft.TextAlign.LEFT,
        )
        source_field = ft.TextField(
            label="Source character", width=150, max_length=16,
            text_align=ft.TextAlign.LEFT,
        )
        replacement_field = ft.TextField(
            label="Replacement character", width=190, max_length=16,
            text_align=ft.TextAlign.LEFT,
        )
        mapping_list = ft.Column(spacing=6)
        count_label = ft.Text(size=12, color=ft.Colors.GREY_600)

        def refresh_mapping_list():
            mapping_list.controls.clear()
            count_label.value = f"{len(editor_mapping)} mappings"
            for source in sorted(editor_mapping, key=lambda x: (x.upper(), x)):
                replacement = editor_mapping[source]

                def remove(e, key=source):
                    editor_mapping.pop(key, None)
                    refresh_mapping_list()
                    page.update()
                    notify(f"Mapping for {key!r} removed.")

                def change(e, key=source):
                    edit_source = ft.TextField(
                        label="Source character", value=key,
                        text_align=ft.TextAlign.LEFT,
                    )
                    edit_replacement = ft.TextField(
                        label="Replacement character", value=editor_mapping[key],
                        text_align=ft.TextAlign.LEFT,
                    )
                    dialog = ft.AlertDialog(
                        modal=True,
                        title=ft.Text("Edit mapping"),
                        content=ft.Column([edit_source, edit_replacement], tight=True, width=320),
                    )

                    def save_edit(ev):
                        try:
                            new_source = edit_source.value or ""
                            new_replacement = edit_replacement.value or ""
                            if not is_single_character(new_source) or not is_single_character(new_replacement):
                                raise MappingError("Source and replacement must each be exactly one character.")
                            candidate = dict(editor_mapping)
                            candidate.pop(key)
                            if new_source in candidate:
                                raise MappingError("That source character already exists.")
                            candidate[new_source] = new_replacement
                            validate_mapping(candidate)
                            editor_mapping.clear()
                            editor_mapping.update(candidate)
                            page.close(dialog)
                            refresh_mapping_list()
                            page.update()
                            notify("Mapping updated.")
                        except Exception as ex:
                            report_error("Invalid mapping", ex)

                    dialog.actions = [
                        ft.TextButton("Cancel", on_click=lambda ev: page.close(dialog)),
                        ft.FilledButton("Save changes", on_click=save_edit),
                    ]
                    page.open(dialog)

                mapping_list.controls.append(
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Container(
                                    content=ft.Text(
                                        source, weight=ft.FontWeight.BOLD, size=18,
                                        text_align=ft.TextAlign.LEFT,
                                    ),
                                    width=72,
                                    alignment=ft.alignment.center_left,
                                ),
                                ft.Icon(ft.Icons.ARROW_FORWARD, size=16, color=ft.Colors.GREY_500),
                                ft.Container(
                                    content=ft.Text(
                                        replacement, size=19,
                                        text_align=ft.TextAlign.LEFT,
                                    ),
                                    width=72,
                                    alignment=ft.alignment.center_left,
                                ),
                                ft.Container(expand=True),
                                ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Edit mapping", on_click=change),
                                ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Remove mapping", on_click=remove),
                            ],
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            alignment=ft.MainAxisAlignment.START,
                            spacing=12,
                        ),
                        padding=ft.padding.symmetric(horizontal=12, vertical=5),
                        bgcolor=ft.Colors.WHITE,
                        border=ft.border.all(1, "#E5E9F2"),
                        border_radius=12,
                        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
                    )
                )

        def add_mapping(e):
            source = source_field.value or ""
            replacement = replacement_field.value or ""
            try:
                if not is_single_character(source) or not is_single_character(replacement):
                    raise MappingError("Enter exactly one character in each field.")
                if source in editor_mapping:
                    raise MappingError("This source character already exists.")
                candidate = dict(editor_mapping)
                candidate[source] = replacement
                validate_mapping(candidate)
                editor_mapping.clear()
                editor_mapping.update(candidate)
                source_field.value = ""
                replacement_field.value = ""
                refresh_mapping_list()
                page.update()
                notify("Mapping added.")
            except Exception as ex:
                report_error("Could not add mapping", ex)

        def save_layout(e):
            nonlocal editor_id, active_id, view_mode, current_tab
            name = (name_field.value or "").strip()
            if not name:
                show_error("Layout name required", "Enter a name for this layout before saving.")
                return
            try:
                validate_mapping(editor_mapping)
                now = datetime.now(timezone.utc).isoformat(timespec="seconds")
                if editor_id is None:
                    new_id = uuid.uuid4().hex[:12]
                    layouts[new_id] = {
                        "id": new_id,
                        "name": name,
                        "mapping": dict(editor_mapping),
                        "created_at": now,
                        "updated_at": now,
                    }
                    active_id = new_id
                else:
                    layouts[editor_id]["name"] = name
                    layouts[editor_id]["mapping"] = dict(editor_mapping)
                    layouts[editor_id]["updated_at"] = now
                persist()
                view_mode = "normal"
                current_tab = "layouts"
                notify("Layout saved and set as active.")
                render()
            except Exception as ex:
                report_error("Could not save layout", ex)

        refresh_mapping_list()
        return ft.Column(
            [
                ft.Row(
                    [
                        ft.IconButton(ft.Icons.ARROW_BACK, tooltip="Back to layouts", on_click=back_to_layouts),
                        ft.Text("Create Layout" if editor_id is None else "Edit Layout", size=25, weight=ft.FontWeight.BOLD),
                    ]
                ),
                name_field,
                ft.Text("Character mappings", size=17, weight=ft.FontWeight.BOLD),
                ft.Text(
                    "Each source and replacement must be one Unicode character. Replacement characters must be unique.",
                    size=12, color=ft.Colors.GREY_700,
                ),
                ft.ResponsiveRow(
                    [
                        ft.Container(content=source_field, col={"xs": 12, "sm": 4}),
                        ft.Container(content=replacement_field, col={"xs": 12, "sm": 5}),
                        ft.Container(
                            content=ft.FilledButton("Add mapping", icon=ft.Icons.ADD, on_click=add_mapping),
                            col={"xs": 12, "sm": 3},
                            alignment=ft.alignment.center_left,
                        ),
                    ],
                    spacing=8,
                    run_spacing=8,
                ),
                ft.Row(
                    [
                        ft.Text("Source", weight=ft.FontWeight.BOLD, width=72),
                        ft.Text("Replacement", weight=ft.FontWeight.BOLD, expand=True),
                        ft.Text("Actions", weight=ft.FontWeight.BOLD),
                    ]
                ),
                count_label,
                ft.Container(content=mapping_list, padding=ft.padding.only(bottom=8)),
                ft.Row(
                    [
                        ft.FilledButton("Save Layout", icon=ft.Icons.SAVE, on_click=save_layout),
                        ft.OutlinedButton("Cancel", on_click=back_to_layouts),
                    ],
                    wrap=True,
                ),
            ],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

    def back_to_layouts(e=None):
        nonlocal view_mode, current_tab
        view_mode = "normal"
        current_tab = "layouts"
        render()

    def export_to_file(layout_id: str):
        try:
            layout = layouts[layout_id]
            content = export_layout(layout)

            filename = "".join(
                c if c.isalnum() or c in "-_" else "_"
                for c in layout["name"]
            ) + ".json"

            is_mobile = page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)

            if is_mobile:
                # Flet 0.28 cannot write a picked file on mobile, so show the JSON
                # and let the user copy it instead.
                json_field = ft.TextField(
                    value=content,
                    multiline=True,
                    read_only=True,
                    min_lines=8,
                    max_lines=12,
                    text_size=12,
                    text_align=ft.TextAlign.LEFT,
                )
                dialog = ft.AlertDialog(
                    modal=True,
                    title=ft.Text("Export layout"),
                    content=ft.Column(
                        [
                            ft.Text(
                                "Copy this JSON and save or share it. "
                                "You can import it later with Import JSON.",
                                size=12,
                            ),
                            json_field,
                        ],
                        tight=True,
                        width=340,
                        scroll=ft.ScrollMode.AUTO,
                    ),
                )

                def copy_json(ev):
                    safe_copy(content)

                dialog.actions = [
                    ft.FilledButton("Copy JSON", icon=ft.Icons.CONTENT_COPY, on_click=copy_json),
                    ft.TextButton("Close", on_click=lambda ev: page.close(dialog)),
                ]
                page.open(dialog)
                return

            def on_save_result(e: ft.FilePickerResultEvent):
                if not e.path:
                    return
                try:
                    Path(e.path).write_text(content, encoding="utf-8")
                    notify("Layout exported successfully.")
                except Exception as ex:
                    report_error("Export failed", ex)

            file_picker.on_result = on_save_result
            file_picker.save_file(
                dialog_title="Export layout",
                file_name=filename,
            )

        except Exception as ex:
            report_error("Could not export layout", ex)

    def import_from_file(e=None):
        def on_pick_result(ev: ft.FilePickerResultEvent):
            if not ev.files:
                return
            selected = ev.files[0]
            try:
                if not selected.path:
                    raise ValueError("The selected file path is unavailable in this app mode.")
                content = Path(selected.path).read_text(encoding="utf-8-sig")
                imported = parse_import(content)
                new_id = uuid.uuid4().hex[:12]
                imported["id"] = new_id
                layouts[new_id] = imported
                persist()
                notify(f"Imported ‘{imported['name']}’. It is ready to activate.")
                render()
            except Exception as ex:
                report_error("Import failed", ex)
        file_picker.on_result = on_pick_result
        file_picker.pick_files(
            dialog_title="Import layout",
            allowed_extensions=["json"],
            allow_multiple=False,
            file_type=ft.FilePickerFileType.CUSTOM,
        )

    content_host = ft.Container(expand=True, padding=ft.padding.symmetric(horizontal=14, vertical=16))

    def render():
        nonlocal current_tab
        if view_mode == "editor":
            content_host.content = editor_view()
            nav_selected = 1
        elif current_tab == "layouts":
            content_host.content = layouts_view()
            nav_selected = 1
        else:
            content_host.content = home_view()
            nav_selected = 0

        nav = ft.NavigationBar(
            selected_index=nav_selected,
            bgcolor=ft.Colors.WHITE,
            indicator_color="#E7ECFF",
            elevation=3,
            destinations=[
                ft.NavigationBarDestination(icon=ft.Icons.HOME_OUTLINED, selected_icon=ft.Icons.HOME, label="Home"),
                ft.NavigationBarDestination(icon=ft.Icons.LAYERS_OUTLINED, selected_icon=ft.Icons.LAYERS, label="Layouts"),
            ],
            on_change=on_nav_change,
        )
        page.controls.clear()
        page.add(
            ft.Column(
                [
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.Container(
                                    content=ft.Image(
                                        src="images/code_talk_logo.png",
                                        width=42,
                                        height=42,
                                        fit=ft.ImageFit.CONTAIN,
                                    ),
                                    width=46,
                                    height=46,
                                    border_radius=12,
                                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                                ),
                                ft.Column(
                                    [
                                        ft.Text(APP_NAME, size=20, weight=ft.FontWeight.BOLD, color="#17213B"),
                                        ft.Text("Personal character languages", size=10, color=ft.Colors.GREY_600),
                                    ],
                                    spacing=0,
                                ),
                                ft.Container(expand=True),
                            ]
                        ),
                        padding=ft.padding.symmetric(horizontal=20, vertical=14),
                        border=ft.border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
                    ),
                    content_host,
                    nav,
                ],
                spacing=0,
                expand=True,
            )
        )
        page.update()

    def on_nav_change(e):
        nonlocal current_tab, view_mode
        view_mode = "normal"
        current_tab = "home" if e.control.selected_index == 0 else "layouts"
        render()

    render()


def safe_main(page: ft.Page):
    """Show any startup crash on screen instead of a blank page."""
    import traceback

    try:
        main(page)
    except Exception:
        page.controls.clear()
        page.add(
            ft.SafeArea(
                ft.Column(
                    [
                        ft.Text("Startup error", size=20, weight=ft.FontWeight.BOLD),
                        ft.Text(traceback.format_exc(), selectable=True, size=12),
                    ],
                    scroll=ft.ScrollMode.AUTO,
                    expand=True,
                )
            )
        )
        page.update()


if __name__ == "__main__":
    ft.app(target=safe_main, assets_dir="assets")
