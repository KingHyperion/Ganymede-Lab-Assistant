from nicegui import ui
from inventory import inventory
from theme import accent_heading
from item_dialogs import build_item_dialogs
from helpers import format_quantity, get_projects_using_item


def render_inventory_tab(refreshers):
    accent_heading("Workshop", "Inventory", "& Resources").classes("mb-4")

    open_add_dialog, open_edit_dialog = build_item_dialogs(refreshers)

    with ui.row().classes("w-full items-center justify-between mb-4 gap-4"):
        search_query = ui.input(
            placeholder="Search by name, category, bin, project, or tags..."
        ).props('dark input-class="text-white"')
        ui.button("Add item", icon="add", on_click=lambda: open_add_dialog()).classes(
            "bg-purple-600 text-white"
        )

    table_columns = [
        {"name": "name", "label": "Item Description", "field": "name", "align": "left"},
        {"name": "category", "label": "Category", "field": "category"},
        {"name": "qty", "label": "Quantity / Status", "field": "formatted_qty"},
        {"name": "tags", "label": "Tags", "field": "tags_str"},
        {"name": "used_in", "label": "Used In Projects", "field": "used_in_str"},
        {"name": "bin", "label": "Storage Bin", "field": "bin"},
        {"name": "actions", "label": "", "field": "actions"},
    ]

    inv_table = ui.table(columns=table_columns, rows=[], row_key="id").classes(
        "bg-gray-800 text-white w-full"
    )
    inv_table.add_slot(
        "body-cell-actions",
        r"""
        <q-td :props="props">
            <q-btn flat dense color="purple-3" icon="edit" @click="() => $parent.$emit('edit', props.row.id)" />
        </q-td>
    """,
    )
    inv_table.on("edit", lambda e: open_edit_dialog(e.args))

    def refresh_table():
        query = (
            search_query.value.lower() if (search_query and search_query.value) else ""
        )

        table_rows = []
        for item in inventory:
            r = item.copy()
            r["formatted_qty"] = format_quantity(item)
            r["tags_str"] = ", ".join(item.get("tags", []))
            r["used_in_str"] = get_projects_using_item(item["id"])
            table_rows.append(r)

        if not query:
            filtered = table_rows
        else:
            filtered = []
            for item in table_rows:
                tags_list = item.get("tags", [])
                tag_match = any(query in tag.lower() for tag in tags_list)

                if (
                    query in item.get("name", "").lower()
                    or query in item.get("category", "").lower()
                    or query in item.get("bin", "").lower()
                    or query in item["used_in_str"].lower()
                    or tag_match
                ):
                    filtered.append(item)

        inv_table.rows = filtered
        inv_table.update()

    search_query.on("update:model-value", refresh_table)
    refreshers.append(refresh_table)

    refresh_table()
