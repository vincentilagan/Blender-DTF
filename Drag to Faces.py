bl_info = {
    "name": "Drag to Faces V.1 by Vincent Ilagan",
    "author": "Vincent Ilagan",
    "version": (2, 1, 0),
    "blender": (3, 0, 0),
    "location": "View3D > Asset Browser Drag & Drop",
    "description": "True drag & drop materials to selected faces only",
    "category": "Material",
}

import bpy
import bmesh
from bpy.types import Operator, PropertyGroup, Panel, Menu
from bpy.props import PointerProperty, BoolProperty, StringProperty
import os

# ==================== GLOBAL SETTINGS ====================
class DTF_GlobalSettings(PropertyGroup):
    auto_create_slot: BoolProperty(
        name="Auto Create Slot",
        description="Automatically create new material slot when dragging",
        default=True
    )
    auto_assign: BoolProperty(
        name="Auto Assign to Selected",
        description="Automatically assign to selected faces only",
        default=True
    )
    keep_original: BoolProperty(
        name="Keep Original Material",
        description="Keep original material as separate slot",
        default=True
    )
    show_previews: BoolProperty(
        name="Show Material Previews",
        description="Display material previews in menu",
        default=True
    )

# ==================== MAIN OPERATOR ====================
class DTF_OT_DragDropMaterial(Operator):
    bl_idname = "dtf.drag_drop_material"
    bl_label = "Drag & Drop Material to Faces"
    bl_description = "Drag material to assign ONLY to selected faces"
    
    material_name: StringProperty(name="Material Name")
    
    def execute(self, context):
        obj = context.active_object
        props = context.scene.dtf_global
        
        if not obj or obj.mode != 'EDIT':
            self.report({'ERROR'}, "Select faces in Edit Mode first!")
            return {'CANCELLED'}
        
        # Get the material (from existing or create new)
        if self.material_name in bpy.data.materials:
            mat = bpy.data.materials[self.material_name]
        else:
            mat = bpy.data.materials.new(name=self.material_name)
            mat.use_nodes = True
            
            # Set color based on name
            if "DTF_Red" in self.material_name:
                mat.diffuse_color = (1, 0, 0, 1)
            elif "DTF_Blue" in self.material_name:
                mat.diffuse_color = (0, 0.5, 1, 1)
            elif "DTF_Green" in self.material_name:
                mat.diffuse_color = (0, 1, 0, 1)
        
        # Get selected faces
        bm = bmesh.from_edit_mesh(obj.data)
        selected_faces = [f for f in bm.faces if f.select]
        
        if not selected_faces:
            self.report({'ERROR'}, "No faces selected!")
            return {'CANCELLED'}
        
        # ==================== AUTO ASSIGN LOGIC ====================
        if props.auto_create_slot:
            # Create NEW material slot (always)
            if mat.name not in obj.data.materials:
                obj.data.materials.append(mat)
            
            new_index = obj.data.materials.find(mat.name)
            obj.active_material_index = new_index
            
            # Assign to selected faces
            for face in selected_faces:
                face.material_index = new_index
            
            bmesh.update_edit_mesh(obj.data)
            self.report({'INFO'}, f"Material '{mat.name}' assigned to {len(selected_faces)} faces")
        else:
            # Just assign to active slot
            bpy.ops.object.material_slot_assign()
        
        return {'FINISHED'}

# ==================== MATERIAL PREVIEW OPERATOR ====================
class DTF_OT_SimulateDrag(Operator):
    bl_idname = "dtf.simulate_drag"
    bl_label = "Drag Material to Faces"
    bl_description = "Drag and drop materials with previews"
    
    def execute(self, context):
        obj = context.active_object
        if not obj:
            self.report({'ERROR'}, "No active object")
            return {'CANCELLED'}
        
        # Open material selector with preview
        return context.window_manager.invoke_popup(self, width=350)
    
    def draw(self, context):
        layout = self.layout
        props = context.scene.dtf_global
        
        # Header
        box = layout.box()
        box.label(text="Drag Material to Selected Faces", icon='BRUSH_DATA')
        box.label(text="Click any material below:")
        
        # Material preview grid
        materials = [mat for mat in bpy.data.materials if mat.name != "Dots Stroke"]
        
        if not materials:
            layout.label(text="No materials found", icon='ERROR')
            layout.label(text="Create some materials first")
            return
        
        # Grid layout for previews
        grid = layout.grid_flow(row_major=True, columns=2, even_columns=True, even_rows=True)
        
        for mat in materials:
            # Create a box for each material
            mat_box = grid.box()
            mat_box.scale_y = 0.8
            
            # Material preview row
            row = mat_box.row(align=True)
            
            if props.show_previews:
                # Try to display preview (Blender 3.0+)
                try:
                    # Create preview icon
                    icon_id = mat.preview.icon_id
                    if icon_id != 0:
                        row.template_icon(icon_value=icon_id, scale=4.0)
                    else:
                        # Fallback: color box
                        row.template_icon(icon_value=0, scale=4.0)
                        sub = row.row(align=True)
                        sub.scale_x = 0.5
                        sub.scale_y = 0.5
                        sub.prop(mat, "diffuse_color", text="")
                except:
                    # Color box as fallback
                    col_row = row.row(align=True)
                    col_row.scale_y = 2.0
                    col_row.prop(mat, "diffuse_color", text="")
            else:
                # Just show color
                row.prop(mat, "diffuse_color", text="")
            
            # Material name and drag button
            text_col = mat_box.column(align=True)
            text_col.scale_y = 0.8
            text_col.label(text=mat.name[:20])  # Limit name length
            
            # Drag button
            op = text_col.operator(
                "dtf.drag_drop_material",
                text="Use this",
                
            )
            op.material_name = mat.name
        
        # Quick create section
        layout.separator()
        box = layout.box()
        box.label(text="Quick Create Materials:", icon='ADD')
        
        # Color buttons in a row
        row = box.row(align=True)
        row.scale_y = 1.5
        
        # Red
        red_col = row.column(align=True)
        red_col.operator(
            "dtf.drag_drop_material",
            text="",  # Empty text, icon shows color
            icon='COLOR_RED'
        ).material_name = "DTF_Red"
        red_col.label(text="Red")
        
        # Blue
        blue_col = row.column(align=True)
        blue_col.operator(
            "dtf.drag_drop_material",
            text="",
            icon='COLOR_BLUE'
        ).material_name = "DTF_Blue"
        blue_col.label(text="Blue")
        
        # Green
        green_col = row.column(align=True)
        green_col.operator(
            "dtf.drag_drop_material",
            text="",
            icon='COLOR_GREEN'
        ).material_name = "DTF_Green"
        green_col.label(text="Green")
        
        # Yellow
        yellow_col = row.column(align=True)
        yellow_col.operator(
            "dtf.drag_drop_material",
            text="",
            icon='COLOR_YELLOW'
        ).material_name = "DTF_Yellow"
        yellow_col.label(text="Yellow")
        
        # Purple
        purple_col = row.column(align=True)
        purple_col.operator(
            "dtf.drag_drop_material",
            text="",
            icon='COLOR_Violet'
        ).material_name = "DTF_Purple"
        purple_col.label(text="Purple")
        
        # Settings
        layout.separator()
        box = layout.box()
        box.prop(props, "show_previews", 
                text="Show Material Previews", 
                icon='IMAGE_DATA' if props.show_previews else 'HIDE_OFF')

# ==================== QUICK MATERIAL MENU ====================
class DTF_MT_QuickMaterialMenu(Menu):
    bl_label = "Quick Materials"
    bl_idname = "DTF_MT_QuickMaterialMenu"
    
    def draw(self, context):
        layout = self.layout
        
        # Grid layout for quick materials
        grid = layout.grid_flow(row_major=True, columns=3, even_columns=True)
        
        colors = [
            ("Red", 'COLOR_RED', (1, 0, 0, 1)),
            ("Green", 'COLOR_GREEN', (0, 1, 0, 1)),
            ("Blue", 'COLOR_BLUE', (0, 0, 1, 1)),
            ("Yellow", 'COLOR_YELLOW', (1, 1, 0, 1)),
            ("Cyan", 'COLOR_CYAN', (0, 1, 1, 1)),
            ("Magenta", 'COLOR_Violet', (1, 0, 1, 1)),
            ("White", 'COLOR_WHITE', (1, 1, 1, 1)),
            ("Black", 'COLOR_BLACK', (0, 0, 0, 1)),
            ("Gray", 'COLOR_GREY', (0.5, 0.5, 0.5, 1)),
        ]
        
        for name, icon, color in colors:
            col = grid.column(align=True)
            col.scale_y = 1.2
            
            # Color preview box
            row = col.row(align=True)
            row.alignment = 'CENTER'
            
            # Create a custom operator that shows color
            op = row.operator(
                "dtf.drag_drop_material",
                text="",
                icon=icon
            )
            op.material_name = f"DTF_{name}"
            
            col.label(text=name)

# ==================== PIE MENU ====================
class DTF_MT_PieMenu(Menu):
    bl_label = "Drag to Faces"
    bl_idname = "DTF_MT_PieMenu"
    
    def draw(self, context):
        layout = self.layout
        pie = layout.menu_pie()
        
        # Left - Material Browser
        pie.operator("dtf.simulate_drag", text="Material Browser", icon='BRUSH_DATA')
        
        # Right - Quick Materials
        pie.menu("DTF_MT_QuickMaterialMenu", text="Quick Colors", icon='PALETTE')
        
        # Bottom - Settings
        pie.prop(context.scene.dtf_global, "auto_create_slot", 
                text="Auto Create Slot", icon='ADD')
        
        # Top - Assign Toggle
        pie.operator("wm.context_toggle", text="Auto-Assign", 
                    icon='CHECKBOX_HLT' if context.scene.dtf_global.auto_assign else 'CHECKBOX_DEHLT'
                   ).data_path = "scene.dtf_global.auto_assign"
        
        # Top Left - Keep Original
        pie.prop(context.scene.dtf_global, "keep_original", 
                text="Keep Original", icon='MATERIAL')
        
        # Top Right - Preview Toggle
        pie.operator("wm.context_toggle", text="Previews", 
                    icon='IMAGE_DATA' if context.scene.dtf_global.show_previews else 'HIDE_OFF'
                   ).data_path = "scene.dtf_global.show_previews"
        
        # Bottom Left - Help
        pie.operator("wm.url_open", text="Help", icon='HELP').url = "https://github.com/vincentilagan"
        
        # Bottom Right - Refresh
        pie.operator("dtf.refresh_materials", text="Refresh", icon='FILE_REFRESH')

# ==================== PANEL ====================
class DTF_PT_ControlPanel(Panel):
    bl_label = "Drag to Faces V.2"
    bl_idname = "DTF_PT_ControlPanel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Drag to Faces"
    
    def draw(self, context):
        layout = self.layout
        props = context.scene.dtf_global
        
        # Header
        box = layout.box()
        box.label(text="DRAG TO FACES V.2", icon='SOLO_ON')
        box.label(text="by Vincent Ilagan")
        
        # Big Drag Button
        box = layout.box()
        box.scale_y = 1.5
        op = box.operator("dtf.simulate_drag", 
                         text="DRAG MATERIAL TO FACES", 
                         icon='BRUSH_DATA')
        
        # Quick Colors
        box = layout.box()
        box.label(text="Quick Colors:", icon='PALETTE')
        
        row = box.row(align=True)
        colors = [("Red", 'COLOR_RED'), ("Blue", 'COLOR_BLUE'), 
                 ("Green", 'COLOR_GREEN'), ("Yellow", 'COLOR_YELLOW')]
        
        for name, icon in colors:
            op = row.operator("dtf.drag_drop_material", text="", icon=icon)
            op.material_name = f"DTF_{name}"
            row.separator()
        
        # Settings
        box = layout.box()
        box.label(text="Settings:", icon='PREFERENCES')
        
        col = box.column(align=True)
        col.prop(props, "auto_create_slot", 
                text="Auto Create Slot", 
                icon='ADD' if props.auto_create_slot else 'REMOVE')
        
        col.prop(props, "auto_assign", 
                text="Auto Assign to Selected", 
                icon='RESTRICT_SELECT_OFF' if props.auto_assign else 'RESTRICT_SELECT_ON')
        
        col.prop(props, "keep_original", 
                text="Keep Original Material", 
                icon='MATERIAL')
        
        col.prop(props, "show_previews", 
                text="Show Previews", 
                icon='IMAGE_DATA' if props.show_previews else 'HIDE_OFF')
        
        # Instructions
        box = layout.box()
        box.label(text="How to Use:", icon='INFO')
        
        col = box.column(align=True)
        col.label(text="1. Select faces in Edit Mode")
        col.label(text="2. Press [D] key")
        col.label(text="3. Click any material")
        col.label(text="4. Only selected faces update!")
        
        # Status
        box = layout.box()
        box.label(text="Status:", icon='VIEWZOOM')
        
        if props.auto_create_slot:
            box.label(text="✓ Auto-Create: ON", icon='CHECKMARK')
        if props.auto_assign:
            box.label(text="✓ Auto-Assign: ON", icon='CHECKMARK')
        if props.show_previews:
            box.label(text="✓ Previews: ON", icon='CHECKMARK')

# ==================== KEYMAP ====================
addon_keymaps = []

def register_keymaps():
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon
    
    if kc:
        km = kc.keymaps.new(name='3D View', space_type='VIEW_3D')
        
        # Main D key for material browser
        kmi = km.keymap_items.new('dtf.simulate_drag', 'D', 'PRESS', shift=False, ctrl=False)
        addon_keymaps.append((km, kmi))
        
        # Shift+D for pie menu
        kmi = km.keymap_items.new('wm.call_menu_pie', 'D', 'PRESS', shift=True, ctrl=False)
        kmi.properties.name = "DTF_MT_PieMenu"
        addon_keymaps.append((km, kmi))
        
        # Alt+D for quick colors
        kmi = km.keymap_items.new('wm.call_menu', 'D', 'PRESS', alt=True)
        kmi.properties.name = "DTF_MT_QuickMaterialMenu"
        addon_keymaps.append((km, kmi))

def unregister_keymaps():
    for km, kmi in addon_keymaps:
        km.keymap_items.remove(kmi)
    addon_keymaps.clear()

# ==================== REGISTRATION ====================
classes = (
    DTF_GlobalSettings,
    DTF_OT_DragDropMaterial,
    DTF_OT_SimulateDrag,
    DTF_MT_QuickMaterialMenu,
    DTF_MT_PieMenu,
    DTF_PT_ControlPanel,
)

def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    
    bpy.types.Scene.dtf_global = PointerProperty(type=DTF_GlobalSettings)
    register_keymaps()
    
    print("=" * 50)
    print("Drag to Faces V.2.1 by Vincent Ilagan - INSTALLED!")
    print("Hotkeys:")
    print("  [D] - Material Browser with Previews")
    print("  [Shift+D] - Pie Menu")
    print("  [Alt+D] - Quick Colors")
    print("=" * 50)

def unregister():
    unregister_keymaps()
    
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    
    del bpy.types.Scene.dtf_global

if __name__ == "__main__":
    register()