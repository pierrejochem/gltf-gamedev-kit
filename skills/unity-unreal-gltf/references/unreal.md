# Unreal (not run here; checked against docs and reports, December 2026)

- Import through Interchange: drag into the Content Browser, or File > Import Into Level for a
  whole scene. Current release: 5.9.
- Units are centimetres, Z up, left-handed; the importer converts from glTF metres, Y up.
  Check the size in the viewport after the first import of each source tool.
- Forward differs: Unreal faces +X. Fix once with a rotation offset in the pipeline settings or
  on the component, not per asset by hand.
- Skeletal meshes split into several assets: choose a pipeline setting that combines them
  (a reported 5.8 regression). Verify bone count and animation length after upgrades.
- Collision: `UCX_` names are reported not to work reliably from glTF, and Import Into Level
  may skip them. Check Show Simple Collision.
- Materials become instances of the glTF parent materials; keep edits in your own instances.
- Automate with the editor's Python (`unreal.InterchangeManager`) and commit the pipeline
  assets so every machine imports the same way.
