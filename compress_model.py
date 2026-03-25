import pygltflib
from PIL import Image
import numpy as np
import os
import struct

glb_path = "models/manor_torch.glb"
output_path = "models/manor_torch_compressed.glb"

gltf = pygltflib.GLTF2.load(glb_path)

for i, image in enumerate(gltf.images):
    if image.uri and not image.uri.startswith('data:'):
        full_path = os.path.join(os.path.dirname(glb_path), image.uri)
        if os.path.exists(full_path):
            img = Image.open(full_path)
            img = img.resize((img.width // 2, img.height // 2), Image.LANCZOS)
            new_path = os.path.splitext(image.uri)[0] + "_compressed" + os.path.splitext(image.uri)[1]
            img.save(os.path.join(os.path.dirname(glb_path), new_path), quality=70)
            image.uri = new_path
            print(f"Compressed texture: {image.uri}")

for i, texture in enumerate(gltf.textures):
    if texture.source is not None and texture.source < len(gltf.images):
        source_img = gltf.images[texture.source]
        if hasattr(source_img, 'data') and source_img.data:
            data = np.array(source_img.data)
            if len(data.shape) == 1:
                data = data.reshape(source_img.height, source_img.width, 4)
            data = data[::2, ::2, :]
            source_img.data = data.flatten().tolist()
            source_img.height //= 2
            source_img.width //= 2
            print(f"Reduced embedded texture size")

for i, accessor in enumerate(gltf.accessors):
    if accessor.count > 10000:
        buffer_view = gltf.bufferViews[accessor.bufferView]
        if buffer_view.byteStride and buffer_view.byteStride > 0:
            old_count = accessor.count
            accessor.count = accessor.count // 2
            buffer_view.byteLength = accessor.count * buffer_view.byteStride
            print(f"Reduced accessor count from {old_count} to {accessor.count}")

for buffer in gltf.buffers:
    if buffer.uri and not buffer.uri.startswith('data:'):
        full_path = os.path.join(os.path.dirname(glb_path), buffer.uri)
        if os.path.exists(full_path):
            with open(full_path, 'rb') as f:
                data = f.read()
            original_size = len(data)
            import zlib
            compressed = zlib.compress(data, level=9)
            print(f"Buffer compressed: {original_size} -> {len(compressed)} bytes")
            new_path = buffer.uri + ".zlib"
            with open(os.path.join(os.path.dirname(glb_path), new_path), 'wb') as f:
                f.write(compressed)
            buffer.uri = new_path

gltf.save(output_path)

orig_size = os.path.getsize(glb_path)
new_size = os.path.getsize(output_path)
print(f"\nOriginal: {orig_size / 1024 / 1024:.2f} MB")
print(f"Compressed: {new_size / 1024 / 1024:.2f} MB")
print(f"Reduction: {(1 - new_size/orig_size) * 100:.1f}%")
