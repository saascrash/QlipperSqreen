import ctypes
import fcntl
import mmap
import struct


# Linux framebuffer ioctl constants
FBIOGET_VSCREENINFO = 0x4600
FBIOGET_FSCREENINFO = 0x4602

# fb_var_screeninfo: first 8 uint32s are xres, yres, xres_virtual, yres_virtual,
# xoffset, yoffset, bits_per_pixel, grayscale
VSCREENINFO_FMT = "8I"

# fb_fix_screeninfo: we need smem_len (offset 8, uint32) and line_length (offset 48, uint32)
# Full struct is 68 bytes on 32-bit, but we just read enough
FSCREENINFO_SIZE = 80


class Framebuffer:
    def __init__(self, device="/dev/fb0"):
        self.fd = open(device, "r+b", buffering=0)

        # Get variable screen info
        vinfo = bytearray(160)
        fcntl.ioctl(self.fd, FBIOGET_VSCREENINFO, vinfo)
        vals = struct.unpack_from(VSCREENINFO_FMT, vinfo)
        self.width = vals[0]
        self.height = vals[1]
        self.bpp = vals[6]

        # Get fixed screen info
        finfo = bytearray(FSCREENINFO_SIZE)
        fcntl.ioctl(self.fd, FBIOGET_FSCREENINFO, finfo)
        # id is 16 bytes, then smem_start (unsigned long), then smem_len (uint32)
        # On arm64, unsigned long is 8 bytes
        # line_length is at offset 48 on arm64
        self.smem_len = struct.unpack_from("I", finfo, 24)[0]
        self.stride = struct.unpack_from("I", finfo, 48)[0]

        if self.smem_len == 0:
            self.smem_len = self.stride * self.height

        self.fb_map = mmap.mmap(
            self.fd.fileno(), self.smem_len, mmap.MAP_SHARED, mmap.PROT_WRITE | mmap.PROT_READ
        )

        # Activate the DRM plane to point at our fb0 buffer.
        # On rockchip, the u-boot logo uses a separate DRM buffer (RGB888).
        # FBIOPAN_DISPLAY forces the DRM driver to switch the hardware plane
        # to the fb0 mmap region (XRGB8888), making our writes visible.
        FBIOPAN_DISPLAY = 0x4606
        try:
            fcntl.ioctl(self.fd, FBIOPAN_DISPLAY, vinfo)
        except OSError:
            pass  # Not critical — may already be active

    def blit(self, image):
        """Blit a Pillow RGBA image to the full framebuffer."""
        if image.mode != "RGBA":
            image = image.convert("RGBA")
        data = image.tobytes("raw", "BGRA")
        img_stride = self.width * 4

        if img_stride == self.stride:
            self.fb_map.seek(0)
            self.fb_map.write(data)
        else:
            # Handle stride mismatch
            for y in range(self.height):
                offset = y * self.stride
                row_start = y * img_stride
                self.fb_map.seek(offset)
                self.fb_map.write(data[row_start : row_start + img_stride])

    def blit_region(self, image, x, y):
        """Blit a Pillow image to a specific position."""
        if image.mode != "RGBA":
            image = image.convert("RGBA")
        data = image.tobytes("raw", "BGRA")
        w, h = image.size
        img_stride = w * 4

        for row in range(h):
            fb_offset = (y + row) * self.stride + x * 4
            row_start = row * img_stride
            self.fb_map.seek(fb_offset)
            self.fb_map.write(data[row_start : row_start + img_stride])

    def clear(self, color=(0, 0, 0, 255)):
        """Fill entire framebuffer."""
        r, g, b, a = color
        pixel = struct.pack("BBBB", b, g, r, a)  # BGRA
        row = pixel * self.width
        if len(row) == self.stride:
            self.fb_map.seek(0)
            self.fb_map.write(row * self.height)
        else:
            padding = b"\x00" * (self.stride - len(row))
            for y in range(self.height):
                self.fb_map.seek(y * self.stride)
                self.fb_map.write(row + padding)

    def close(self):
        if self.fb_map:
            self.fb_map.close()
        if self.fd:
            self.fd.close()
