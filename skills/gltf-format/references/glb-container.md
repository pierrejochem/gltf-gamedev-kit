# GLB (binary glTF, container version 2)

```
offset size field
0      4    magic   0x46546C67  "glTF"
4      4    version 2
8      4    length  total file bytes
12     4    chunk0 length (multiple of 4)
16     4    chunk0 type 0x4E4F534A "JSON"   -- must be first, exactly one
20     n    UTF-8 JSON, padded with spaces (0x20)
20+n   4    chunk1 length
+4     4    chunk1 type 0x004E4942 "BIN\0"  -- optional, at most one, second
+4     m    binary, padded with zeros
```
- All uint32 little-endian. Max file 2^32-1 bytes by the length field. Skip unknown chunk types after these.
- `buffers[0]` without `uri` is the BIN chunk. `byteLength` may be up to 3 bytes smaller than the chunk.
- Media types: `model/gltf-binary` (.glb), `model/gltf+json` (.gltf).

## Read (pseudocode)
```
require size >= 20 and u32(0)==MAGIC and u32(4)==2 and u32(8)==size
off = 12
while off < size:
    len, type = u32(off), u32(off+4)
    require len % 4 == 0 and off+8+len <= size
    keep chunk; off += 8+len
require first chunk is JSON
```
## Write
```
json = utf8(minified); pad with ' ' to 4
bin  = concat(all buffer views, each start aligned to 4); pad with 0 to 4
length = 12 + 8 + len(json) + (8 + len(bin) if bin)
```
When merging buffers, shift every `bufferView.byteOffset` (and the meshopt extension's offset).
Images inside a GLB use `{bufferView, mimeType}`.

## URIs (.gltf)
Data URIs (`data:application/octet-stream;base64,...`) or relative paths, percent-encoded.

## Coming: GLB version 3 (glTF 2.1)
Announced June 2026: 64-bit length fields plus a reserved encoding field. Importers will need to
read v2 and v3. Branch on the version field now and reject what you do not implement.
