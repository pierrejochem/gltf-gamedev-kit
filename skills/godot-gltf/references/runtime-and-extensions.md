# Runtime load / save and custom extensions

The load, save and extension code below ran in Godot 4.8 (load a GLB, play its clips, export it
again, read `extras` in an extension, and the failure on a required unsupported extension).

```gdscript
func load_glb(path: String) -> Node:
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err := doc.append_from_file(path, state)   # or append_from_buffer(bytes, base_path, state)
    if err != OK:
        push_error("glTF load failed: %s" % error_string(err))
        return null
    return doc.generate_scene(state)

func save_glb(root: Node, path: String) -> Error:   # .glb = binary, .gltf = text
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var err := doc.append_from_scene(root, state)
    return err if err != OK else doc.write_to_filesystem(state, path)
```
Editor name-suffix handling does not all apply at runtime.

## GLTFDocumentExtension hooks
Import order: _import_preflight, _get_supported_extensions, _parse_node_extensions,
_import_post_parse, _import_pre_generate, _generate_scene_node, _import_node, _import_post.
Export: _export_preflight, _convert_scene_node, _export_preserialize, _export_node, _export_post.

```gdscript
@tool
class_name GameTagsExtension
extends GLTFDocumentExtension

func _import_node(state: GLTFState, gltf_node: GLTFNode, json: Dictionary, node: Node) -> Error:
    var extras: Dictionary = json.get("extras", {})
    if extras.has("team"):
        node.set_meta("team", extras["team"])
    return OK
# once: GLTFDocument.register_gltf_document_extension(GameTagsExtension.new())
```
Declare an extension in `_get_supported_extensions()` so files requiring it are accepted.
Extension instances are duplicated per run: keep state in GLTFState.set_additional_data.

## Export settings
root_node_mode (single root marker / keep root / multi root), image_format, lossy_quality,
texture_map_mode, visibility_mode.
