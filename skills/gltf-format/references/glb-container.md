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
- `buffers[0]` without `uri` is the BIN chunk. The chunk may be longer than
  `byteLength` (padding), never shorter. A GLB may still reference external buffers and images.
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
Only data URIs and relative paths are in scope (relative IRIs, so non-ASCII is allowed; percent-encode
for portability). Buffer data URIs: `application/octet-stream` or `application/gltf-buffer`; image data
URIs carry the image's real media type.
Recommended on load: trim leading/trailing spaces and control characters, drop tab/LF/CR, turn `\` into
`/`, then resolve inside the asset folder only.

## JSON
UTF-8 without BOM. Duplicate names: the last one wins (avoid them). Unknown properties do not make a
file invalid. Padding may be any JSON whitespace; writers normally use spaces.

## Coming: GLB version 3 (glTF 2.1)
Announced June 2026: 64-bit length fields plus a reserved encoding field. Importers will need to
read v2 and v3. Branch on the version field now and reject what you do not implement.
