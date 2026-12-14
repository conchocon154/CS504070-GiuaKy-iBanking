/** Đọc kích thước ảnh PNG từ phần đầu file (khối IHDR). */
export function imageSize(buf) {
  if (buf.readUInt32BE(0) !== 0x89504e47) throw new Error('Chỉ hỗ trợ ảnh PNG')
  return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) }
}
