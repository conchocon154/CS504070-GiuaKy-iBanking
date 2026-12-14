export default function Terms() {
  return (
    <div className="terms" tabIndex={0} aria-label="Thoả thuận và điều khoản">
      <h3>Thoả thuận và điều khoản thanh toán học phí</h3>
      <ol>
        <li>
          Người nộp tiền thanh toán <b>toàn bộ</b> khoản học phí của sinh viên được tra cứu theo
          MSSV. Hệ thống không nhận thanh toán một phần.
        </li>
        <li>
          Giao dịch chỉ được thực hiện khi khoản học phí chưa được thanh toán và số dư khả dụng lớn
          hơn hoặc bằng số tiền cần thanh toán.
        </li>
        <li>
          Mã OTP được gửi tới email đăng ký của người nộp tiền, có hiệu lực tối đa 5 phút và chỉ
          dùng được một lần. Không chia sẻ mã OTP cho bất kỳ ai.
        </li>
        <li>
          Nhập sai OTP quá 5 lần hoặc để OTP hết hạn thì giao dịch bị huỷ, số dư không bị trừ.
        </li>
        <li>
          Giao dịch thành công không thể huỷ hoặc hoàn tiền trên hệ thống. Người nộp tiền chịu
          trách nhiệm kiểm tra đúng MSSV và họ tên sinh viên trước khi xác nhận.
        </li>
        <li>Kết quả giao dịch được lưu vào lịch sử và gửi email xác nhận cho người nộp tiền.</li>
      </ol>
    </div>
  )
}
