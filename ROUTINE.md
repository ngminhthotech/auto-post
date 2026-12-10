# Hướng dẫn cho routine

## Chạy không bị hỏi quyền (bắt buộc cho mọi routine, từ 08/11/2026)

Routine chạy không có người ngồi bấm "Cho phép". Lệnh lạ hoặc lệnh ghép dài sẽ bị dừng chờ duyệt hàng giờ. Các lệnh `python3 -m autopost.*`, `render/video.sh`, `python3 render/voice.py`, `ffmpeg`, `git fetch/checkout` đã được cho phép sẵn trong `.claude/settings.json`. Vì vậy:

- Mỗi lần gọi Bash chỉ chạy MỘT lệnh có sẵn ở trên (được thêm `2>&1 | tail -N`). Không ghép `cd ...;`, `&&`, `;`, `$(...)`, biến shell, vòng lặp. Thư mục làm việc luôn là gốc repo, dùng đường dẫn tương đối `out/...`.
- Viết file (JSON bảng tin, chú thích, tiêu đề) bằng công cụ Write/Edit, KHÔNG dùng `cat > file <<'EOF'`, `echo > file` hay `python3 - <<'EOF'`.
- Không tự viết đoạn Python gọi API (`python3 -c "from autopost import ..."`): dùng lệnh có sẵn, ví dụ `python3 -m autopost.bantin trangthai out`.
- Không xóa file bằng `rm`; ghi đè file thì dùng Write.
- Nếu một lệnh vẫn bị chặn: không thử lách, làm tiếp phần còn lại, cuối cùng báo "⚠️ CẦN XỬ LÝ:" kèm đúng lệnh bị chặn.

## Công ty bị chặn và thương hiệu kênh (bắt buộc cho mọi routine, từ 07/12/2026)

- **Công ty bị chặn** (`assets/chan-cong-ty.json`, hiện có Công ty TNHH Công nghệ NhoNho): không bao giờ đưa vào bản tin video, chú thích, timviecso.vn. `autopost.sinhvien` và `autopost.careerviet` tự loại; `autopost.timviecso post` từ chối; `render/voice.py` dừng nếu JSON còn tin của công ty này (bỏ tin, thay tin khác cùng nhóm rồi chạy lại); `autopost.bantin dang` không đăng nếu chú thích còn nhắc; `autopost.timviecso expired --delete` (gỡ hằng ngày) gỡ luôn tin của công ty bị chặn. Tin AI tự quét thêm cũng phải bỏ các công ty này. Kiểm tra tay: `python3 -m autopost.chan kiem out/bangtin.json out/caption-facebook.txt`. Thêm công ty mới bằng một dòng trong file JSON đó.
- **Thương hiệu kênh là Tìm Việc Số (timviecso.vn), không phải Design24.** Logo trên video là logo Tìm Việc Số (`video/public/logo-tvs.png`). Lời kêu gọi theo dõi, cả lời đọc lẫn chú thích: "Theo dõi timviecso.vn" / "Theo dõi Tìm Việc Số"; không viết, không đọc "Theo dõi Design24", không ghi design24.vn, không hashtag #design24, không "cập nhật bởi Học viện Design24". Phần người dẫn tự giới thiệu (Hoài Anh, CEO và Founder Design24) giữ nguyên vì đó là chức danh của người dẫn.

## Routine bản tin video (7:00 mỗi sáng, luồng chuẩn từ 02/11/2026)


Một video bản tin mỗi ngày, đăng 7:00 (giờ Việt Nam) lên Facebook, TikTok @timviecso.vn và YouTube qua Buffer (id kênh trong `channels.json`), rồi thêm video vào mục Video của timviecso.vn (bước 6b). Bản mẫu chuẩn: `/mnt/project-files/auto-post/bai-2026-11-01-1706/` (video, `bangtin.json`, chú thích).

Thứ tự video (không đảo, không trộn vùng): mở đầu sinh viên → tổng quan việc làm bán thời gian Cần Thơ → Thực tập → Part-time theo ca → Cộng tác viên → việc làm toàn thời gian Cần Thơ → Đồng bằng sông Cửu Long → TP. Hồ Chí Minh → làm thêm an toàn → ứng tuyển thế nào → kết. Không có cảnh lương cao nhất, nhà tuyển dụng, ngành, sắp hết hạn (các cảnh này trộn nhiều vùng).

1. Việc làm bán thời gian Cần Thơ (phần chính): `python3 -m autopost.sinhvien --out out/sinhvien.json` gom tin từ vieclamcantho.com.vn (mục Bán thời gian, Thực tập) và vieclam24h.vn (tin Cần Thơ), đã bỏ tin hết hạn, ngoài Cần Thơ, đăng chung nhiều tỉnh, bảo hiểm, tài chính, trả góp, bất động sản, đòi phí. Mở tin gốc của các tin định đưa lên video để kiểm tra. Ghi `freelance` theo bản mẫu: `name` "Việc làm bán thời gian Cần Thơ", `label` "VIỆC LÀM BÁN THỜI GIAN", `say` "việc làm bán thời gian tại Cần Thơ", `place` "Cần Thơ", `total`, `stats` (số tin từng nhóm), `payNote`, 3 `groups` (Thực tập, Part-time theo ca, Cộng tác viên), mỗi nhóm tối đa 6 tin có `tag`, `area` "Cần Thơ", `note` (ca làm, phụ cấp, yêu cầu ngắn), và 4 `tips` an toàn. Tất cả việc bán thời gian đều phải ở Cần Thơ.
2. Việc làm toàn thời gian (từ 04/12/2026, chủ dự án yêu cầu tăng việc miền Tây và TP.HCM): khoảng 30 tin mới, còn hạn: CẦN THƠ 8 tin (danh sách, tối đa 10), ô miền Tây ĐBSCL 6 tỉnh khác nhau x 2 tin = 12 tin (tối đa 6 tỉnh, mỗi tỉnh đúng 2 tin; ưu tiên An Giang, Kiên Giang, Vĩnh Long, Đồng Tháp, Tiền Giang, Sóc Trăng, Bạc Liêu, Cà Mau, Hậu Giang, Bến Tre, Trà Vinh, Long An), danh sách TP. HỒ CHÍ MINH 10 tin (tối đa 10). Khung video tự thu gọn để vừa (RegionScene tối đa 10 việc, WestScene tối đa 6 tỉnh). Nguồn: trước hết CareerViet (`autopost/careerviet.py`, mỗi tin có `id` CareerViet để video lấy logo). Vùng nào CareerViet không đủ tin thì AI tự quét thêm các trang tuyển dụng uy tín bằng WebSearch/WebFetch: VietnamWorks, TopCV, Vieclam24h, JobsGO, ITviec, trang tuyển dụng chính thức của doanh nghiệp (không lấy tin từ nhóm Facebook, Zalo, trang rao vặt). Mỗi tin lấy thêm phải mở tin gốc và đạt đủ: công ty có tên thật (ghi đủ loại hình: Công ty TNHH ..., Công ty CP ..., Ngân hàng TMCP ...), nơi làm việc đúng tỉnh hoặc TP.HCM, còn hạn nộp, có mức lương hoặc "Thỏa thuận", không thu phí, không đa cấp, bảo hiểm hoa hồng, việc online; không trùng tin đã có (so công ty + vị trí). Tin không có `id` CareerViet thì bỏ trường `id` (video dùng biểu tượng ngành thay logo). Ghi nguồn tin vào chú thích Facebook (dòng "Nguồn tổng hợp: ..."). Không đủ tin đạt chuẩn thì đăng ít hơn, không bịa. `sub` của danh sách và ô ghi "Việc làm toàn thời gian". Tên vị trí dưới khoảng 30 ký tự. Video vẫn phải dài 90 đến 180 giây.
3. `python3 render/voice.py <json> --dry-run` rồi `render/video.sh <json> out/video.mp4 --voice --presenter`. Cảnh mở đầu có người dẫn Nguyễn Hoài Anh: `render/presenter.py` gửi ảnh `assets/nguoi-dan.jpg` và lời mở đầu (voice[0]) lên Topview Avatar 4 (hàng đợi API có thể mất 20 đến 40 phút; khóa API Key và UID nằm trong Network secret của môi trường cho api.topview.ai, mất vài phút), trên hình có nhãn "BẢN TIN VIỆC LÀM | NGÀY ...", bảng tên NGUYỄN HOÀI ANH (CEO | FOUNDER DESIGN24) và khung "Dự án được nghiên cứu và phát triển bởi Học viện Design24". Từ 11/11/2026: ảnh người dẫn đổi trang phục theo thứ trong tuần (`assets/nguoi-dan/thu-2.jpg` ... `thu-7.jpg`, `chu-nhat.jpg`, `render/presenter.py` tự chọn theo giờ Việt Nam); khi người dẫn đọc tới số liệu, khung ghi công lần lượt lật sang 5 số (bán thời gian, tổng toàn thời gian, Cần Thơ, Miền Tây, TP.HCM) kèm tiếng "ting ting", thời điểm do `render/pops.py` tự canh theo giọng đọc. Khi xem khung hình, kiểm tra cảnh mở đầu đúng bộ áo của hôm đó. Nếu Topview lỗi hoặc chưa cấu hình, lệnh vẫn dựng xong với ảnh tĩnh và in "CẢNH BÁO người dẫn": vẫn đăng, nhưng báo "⚠️ CẦN XỬ LÝ:" kèm dòng cảnh báo đó. Không có phụ đề. Lời đọc: mở đầu (người dẫn Hoài Anh) "Chào các bạn đến với kênh truyền hình Tìm Việc Số. Tôi là Hoài Anh. Là CEO và Founder của Design24. Đây là Bản tin Tìm Việc Số. Hôm nay, ngày D, tháng M, năm Y, bản tin việc làm dành cho các bạn gồm ... việc làm toàn thời gian: X tại Cần Thơ, Y tại Đồng bằng sông Cửu Long, và Z tại Thành phố Hồ Chí Minh." (dài hơn 300 ký tự thì voice.py tự tách theo câu rồi nối lại) (chỉ nói ngày, không nói giờ, đọc liền một lượt); vùng đọc theo thứ tự "Việc làm toàn thời gian tại Cần Thơ", "Tiếp theo, Đồng bằng sông Cửu Long", "Cuối cùng, Thành phố Hồ Chí Minh". Ứng dụng chỉ nói một lần ở câu kết: "Ứng dụng Tìm Việc Số đã có trên Android và iOS" (để nguyên chữ, không phiên âm; không nói "CH Play", "App Store"). Video dài 90 đến 180 giây (YouTube Shorts tối đa 180 giây). Video không có mã QR, số điện thoại, email trên hình, lời đọc không đọc số điện thoại. Xem khung hình từng cảnh trước khi đăng.
4. Nén và xem khung hình: `python3 -m autopost.bantin nen out/video.mp4` (bản chính `-crf 28 -maxrate 1.0M` thành `out/video-main.mp4`, bản TikTok `-crf 30 -maxrate 0.7M` thành `out/video-tiktok.mp4`, 18 khung hình trong `out/khung.png`, in độ dài). Mở `out/khung.png` bằng Read để xem.
5. Chú thích theo bản mẫu: Facebook liệt kê việc bán thời gian Cần Thơ theo nhóm trước, rồi "Làm thêm an toàn", rồi việc toàn thời gian theo thứ tự Cần Thơ, Miền Tây, TP.HCM, cách ứng tuyển, khối liên hệ dạng chữ (hotline, Zalo, timviecso.vn, email; không ghi design24.vn), nguồn, câu "Theo dõi Tìm Việc Số (timviecso.vn) để không bỏ lỡ việc làm mới", hashtag (có #timviecso, không #design24). YouTube mô tả cũng vậy: bỏ dòng "🏠 Design24", câu cuối "Theo dõi Tìm Việc Số...". TikTok không có số điện thoại, đường link hay lời mời nhắn Zalo, chỉ ghi "timviecso.vn hoặc app Tìm Việc Số trên Android và iOS" và 4 đến 6 hashtag. Không viết "quét mã QR". TikTok (từ 06/11/2026, sau khi nhiều video bị gắn "Vi phạm Nguyên tắc Cộng đồng"): trường `cta` trong JSON không dùng "Inbox", "nhắn tin", "link" (dùng "Xem chi tiết tại timviecso.vn"); không dùng hashtag #vieclamthem #parttime #kiemtienonline; bài TikTok luôn gắn nhãn AI (`isAiGenerated`, `autopost.buffer` tự thêm).
6. Viết bằng Write vào `out/`: `caption-facebook.txt`, `caption-tiktok.txt`, `tiktok-tieude.txt`, `youtube-tieude.txt` (có #Shorts), `youtube-mota.txt`. Rồi đăng cả 3 kênh bằng MỘT lệnh: `python3 -m autopost.bantin dang out --date <yyyy-mm-dd>`. Lệnh tự tải video lên, hẹn 7:00 nếu còn kịp (không thì đăng ngay), ghi `out/ket-qua-<kênh>.json`, lưu thư mục bài vào `/mnt/project-files/auto-post/bai-<ngày>-0700/`, và không bao giờ đăng lại kênh đã đăng (TikTok đã thử thì không thử lại). Khoảng 10 phút sau giờ đăng: `python3 -m autopost.bantin trangthai out`. Cách đăng bên trong (chỉ để tham khảo): Facebook dùng `--metadata '{"facebook":{"type":"post"}}'` (Reels chỉ nhận ≤90 giây); TikTok `--service tiktok --title`; YouTube `--service youtube --title "... #Shorts"`. **TikTok KHÔNG BAO GIỜ đăng lại cùng một video trong ngày**, kể cả khi Buffer báo kẹt "sending" hay lỗi: ngày 03/11 và 05/11 bài "kẹt" thật ra đã lên TikTok, lần thử lại tạo video trùng và TikTok cảnh cáo tài khoản (06/11/2026, thêm 3 cảnh cáo có thể bị cấm). TikTok kẹt thì chỉ ghi vào báo cáo, không thử lại, không xóa rồi đăng lại.
6b. Đăng lên website timviecso.vn (từ 14/11/2026; trang vieclamcantho.tv đã gộp vào timviecso.vn nên KHÔNG đăng lên vieclamcantho.tv nữa): sau khi bài YouTube đã lên (trangthai báo `sent` và có link), chạy `python3 -m autopost.website dang out --date <yyyy-mm-dd>`. Lệnh tự lấy link YouTube qua Buffer (chưa lên thì chờ tối đa 30 phút), thêm video YouTube vào timviecso.vn (API `/videos`, tiêu đề là tiêu đề YouTube bỏ hashtag, mô tả là mô tả YouTube bỏ hashtag), ghi `out/ket-qua-website.json` và chép sang thư mục bài; không bao giờ đăng trùng (đã có ket-qua ok hoặc trang đã có video cùng YouTube id thì bỏ qua). Khóa: biến môi trường `TIMVIECSO_TOKEN` nếu máy chủ đòi, như `autopost.timviecso`. Lỗi thì không ảnh hưởng 3 kênh kia: báo "⚠️ CẦN XỬ LÝ:" kèm dòng lỗi. Xem video đã đăng: `python3 -m autopost.website list`.
Trong video, chú thích và lời đọc không nhắc vieclamcantho.tv hay "kênh truyền hình việc làm Cần Thơ"; địa chỉ kênh là timviecso.vn (nguồn tin vieclamcantho.com.vn vẫn giữ, đó là trang khác).
7. Bài đã được lưu ở bước 6 (chạy lại riêng: `python3 -m autopost.bantin luu out --date <ngày>`); ghi dòng mới vào tab `Lich dang` của sheet "Lich dang" (id, link, trạng thái). Kênh lỗi: ghi lỗi, không đăng lại quá 2 lần.

### Nội dung an toàn (bắt buộc cho mọi video và chú thích, từ 06/11/2026)

Tài khoản TikTok @timviecso.vn đã bị cảnh cáo (thêm 3 lần có thể bị cấm). Tránh mọi thứ khiến video bị xếp vào nhóm lừa đảo việc làm, spam hoặc bị giảm hiển thị; thay bằng cách nói tích cực:

- Không nói, không ghi các từ: phí, đặt cọc, chuyển tiền/chuyển khoản, nạp tiền, nhiệm vụ, hoa hồng, lừa đảo, kiếm tiền, việc nhẹ lương cao, Inbox, nhắn tin, Zalo, tại nhà, online, làm từ xa. Thay "không thu phí" bằng "tin có tên công ty, địa chỉ rõ ràng"; thay cảnh "Làm thêm an toàn" bằng "Mẹo ứng tuyển" (mẫu tự dùng `video/src/v2/safeTips.json`, không cần viết `tips`). `render/voice.py` tự dừng nếu lời đọc còn các từ này: sửa JSON rồi chạy lại, không lách bằng cách viết sai chính tả.
- Bỏ hẳn tin online, tại nhà, cần laptop, làm từ xa (`autopost.sinhvien` đã tự lọc); không đưa tin không có tên công ty.
- Lời mời cuối chỉ là "Xem chi tiết tại timviecso.vn"; không kêu gọi nhắn tin, gọi điện, quét mã, bấm link.
- Chú thích TikTok: 1 đến 2 câu mô tả bản tin (số việc, khu vực), không ghi mức lương theo giờ, không ghi "không đóng phí", không biểu tượng ⚠️, 4 đến 5 hashtag trung tính như #sinhviencantho #vieclamcantho #timviecso #huongnghiep #cantho (không #vieclamthem #parttime #kiemtienonline #vieclamonline).
- Mỗi ngày chỉ 1 video TikTok; không đăng lại, kể cả khi Buffer báo kẹt. `autopost.buffer post` tự chặn bài TikTok thứ hai trong cùng ngày giờ Việt Nam, tính theo giờ đăng (báo "KHÔNG ĐĂNG"; từ 05/12/2026 bỏ khóa 20 giờ để TikTok luôn lên đúng 7:00 cùng Facebook, YouTube): gặp lỗi này thì ghi vào báo cáo, không tìm cách lách. Không xóa bài TikTok trên Buffer rồi đăng lại.
- Bài TikTok luôn gắn nhãn AI (`isAiGenerated`, `autopost.buffer` tự thêm).

## Routine soạn bài (20:00 mỗi tối)

1. Đọc file quy tắc `00_Thuong hieu/Quy tac noi dung tuyen dung` trên Drive. Quy tắc trong file đó luôn được ưu tiên.
2. Kiểm tra thư mục `01_Yeu cau rieng`: có yêu cầu mới thì làm yêu cầu đó trước.
3. Tìm tin tuyển dụng mới ở Cần Thơ, các tỉnh ĐBSCL và TP.HCM. Mở từng tin gốc, chỉ giữ tin còn hạn, có tên công ty, có cách ứng tuyển và không có dấu hiệu lừa đảo.
4. Bỏ tin đã có trong tab `Tin tuyen dung` (trùng link gốc) hoặc đã đăng trong 14 ngày.
5. Ghi tin đạt vào tab `Tin tuyen dung`.
6. Dùng mẫu thương hiệu Tìm Việc Số "Bảng tin tuyển dụng tổng hợp". Mỗi bài tạo một JSON theo `examples/bangtin-mau.json` (tên vị trí dưới khoảng 26 ký tự, mỗi danh sách tối đa 6 tin, ô ĐBSCL tối đa 4 tỉnh). Ảnh: `node render/bangtin.js <json> out/` (dùng `out/bangtin.png`). Video động có nhạc nền: `render/video.sh <json> out/video.mp4 --voice` (Remotion). Trường `co` ghi rõ loại hình công ty (vd. Công ty TNHH ..., Công ty CP ..., Ngân hàng TMCP ...). Thứ tự trong video: Cần Thơ, các tỉnh ĐBSCL, rồi TP.HCM. Mỗi tin nên có trường `id` là mã tin CareerViet để video tự lấy logo và ảnh bìa công ty; cảnh quay nền tự tải từ Mixkit (`BROLL_SET=2` cho bài thứ hai trong ngày). Video không dùng bản đồ, dài ít nhất 90 giây (yêu cầu của chủ dự án), có đủ TP.HCM, cảnh sắp hết hạn nộp, cách ứng tuyển (chọn việc, rồi liên hệ nhà tuyển dụng HOẶC timviecso.vn/app). Không có mã QR, số điện thoại hay email trên hình (TikTok và các mạng xã hội hay giảm hiển thị video có những thứ này); cảnh kết chỉ ghi timviecso.vn và app Tìm Việc Số. Facebook Reels chỉ nhận ≤90 giây nên bài Facebook đăng dạng video thường (metadata facebook type "post"). TikTok dùng bản nén nhẹ (khoảng 13 MB). Bài 8:00 dùng ảnh; bài 14:00 dùng video với nhóm tin khác bài 8:00. Xem lại ảnh và vài khung video trước khi dùng. Thông tin liên hệ lấy từ `assets/brand.json`, không tự sửa.
7. Caption theo mẫu `examples/bai-mau-d24/`: Facebook có danh sách tin theo khu vực, khối liên hệ (hotline, Zalo, timviecso.vn, email; không ghi design24.vn), lời kêu gọi "Theo dõi Tìm Việc Số", cảnh báo không thu phí và 10 đến 15 hashtag (không #design24); TikTok 2 đến 3 câu kèm khoảng 10 hashtag; YouTube tiêu đề dưới 100 ký tự có #Shorts, mô tả có liên hệ và nguồn.
8. Tải ảnh, video, caption lên `03_Cho dang/<ngày>_<giờ>_<chủ đề>/` và thêm 2 dòng vào tab `Lich dang` với trạng thái `Cho dang`.

## Routine đăng bài (8:00 và 14:00)

1. Lấy dòng `Lich dang` đúng ngày và khung giờ, trạng thái `Cho dang`.
2. Tải file từ thư mục bài trên Drive.
3. Chạy `python -m autopost.media <file...> --folder <ngày>` để lấy URL công khai.
4. Lấy id kênh trong `channels.json` (kiểm tra lại bằng `python -m autopost.buffer channels` nếu đăng lỗi).
5. Đăng ngay qua Buffer cho từng kênh, luôn kèm `--service <mạng>`:
   - 8:00: Facebook, `--image-url`.
   - 14:00: TikTok và YouTube với `--video-url --title "<tiêu đề>"`; Facebook với `--video-url` (tự đăng dạng Reels).
6. Ghi id/link bài vào `Lich dang`, đổi trạng thái thành `Da dang`, chuyển thư mục bài sang `05_Da dang`, ghi giờ đăng vào tab `Tin tuyen dung`.
7. Kênh lỗi: ghi lỗi vào cột `Ghi chu / loi`, gửi email báo chủ Trang, không đăng lại quá 2 lần.

## Đăng timviecso.vn

### Đăng tự động khoảng 2 giờ một tin

Tác vụ Claude "Đăng timviecso.vn (2 giờ 1 tin)" chạy `python3 -m autopost.careerviet --max 1` mỗi 2 giờ từ 9h đến 21h, và tác vụ "đợt 7:00" chạy `--max 5` (`.github/workflows/quet-tin.yml` chỉ để chạy tay).

Trang chủ timviecso.vn có 3 cột theo trường `workType`: Thực tập, Bán thời gian, Toàn thời gian. Từ 14/11/2026, mỗi tin được chọn như sau:

1. Thực tập và Bán thời gian / Thời vụ trước: mỗi loại cần 3 tin mỗi ngày (giờ Việt Nam, đếm theo ngày đăng trên trang; đổi bằng `--quota N`). Loại nào hôm nay đăng ít hơn thì trước. Tin lấy từ tìm kiếm theo từ khóa trên CareerViet (thực tập sinh, thực tập, intern; part-time, bán thời gian, thời vụ), loại hình xác định theo `job_type` của CareerViet, nơi làm việc chính ở Cần Thơ, ĐBSCL hoặc TP.HCM. Lọc thêm: bỏ việc online, tại nhà, làm từ xa, bảo hiểm, tài chính, trả góp, bất động sản, đa cấp.
2. Đủ hạn mức (hoặc hết tin thực tập, bán thời gian mới) thì đăng tin toàn thời gian như cũ: khu vực đang thiếu nhất theo tỉ lệ Cần Thơ 4 : ĐBSCL 3 : TP.HCM 2 (hòa thì ưu tiên Cần Thơ, rồi ĐBSCL; khu vực thiếu không có tin mới thì lấy khu vực kế).

Lọc cố định cho mọi tin: còn hạn, có tên công ty, không có dấu hiệu thu phí, chưa có trên trang. Tự gắn logo và link nguồn. Không có tin mới thì chờ lượt sau. Kết quả in `theo_loai_hinh` (số tin từng cột trên trang) và `dang_hom_nay` (số tin từng loại đã đăng hôm nay).

Khi kiểm tra tin vừa đăng (mở link "Nguồn: ..."), với tin Thực tập hoặc Bán thời gian xem thêm: tin gốc đúng là thực tập hoặc bán thời gian, thời vụ (không phải việc toàn thời gian bị gắn nhầm), không phải việc online, tại nhà, cộng tác viên ăn hoa hồng. Sai loại hình thì gỡ.

### Gỡ tin hết hạn (mỗi ngày 0:23)

Tác vụ Claude "Gỡ tin hết hạn timviecso.vn" chạy `python3 -m autopost.timviecso expired --delete`: gỡ mọi tin có hạn nộp trước hôm nay (giờ Việt Nam). Tin không ghi hạn thì giữ. Chạy `expired` không có `--delete` để chỉ xem danh sách.

### Routine rà soát timviecso.vn (tạm dừng)

Tác vụ này đang tắt. Khi bật lại:

1. Chạy `python -m autopost.timviecso list` và lấy các tin đăng từ lần rà trước.
2. Với mỗi tin, mở link "Nguồn: ..." ở cuối mô tả. Gỡ tin (`python -m autopost.timviecso delete <id> --reason "..."`) nếu: tin gốc đã gỡ hoặc hết hạn, công ty đáng ngờ, có dấu hiệu thu phí hay lừa đảo, sai khu vực, hoặc nội dung lỗi nặng (trống, sai lương, sai công ty).
3. Tin chỉ có lỗi nhỏ (dòng thừa như "Phúc lợi:", yêu cầu phân biệt còn sót) thì gỡ rồi đăng lại bản đã sửa bằng `python -m autopost.timviecso post <file.json>`.
4. Đăng thêm tối đa 3 tin TP.HCM mới nhất đã xác minh, theo cách của tác vụ cũ: JSON theo mô tả đầu `autopost/timviecso.py`, `location` là `TP HCM`, tóm tắt bằng lời mình, `source` là link gốc, để trống logo để chương trình tự lấy.
5. Ghi các tin đã gỡ và lý do vào tab `Nhat ky timviecso` của sheet `Lich dang` (tạo tab nếu chưa có: Thời gian, Mã tin, Tiêu đề, Công ty, Việc làm, Lý do).

## Báo cáo hiệu quả hàng tuần (thứ Hai 8:41)

Tác vụ Claude "Báo cáo hiệu quả tuần" chạy `python3 -m autopost.insights --days 7` (số liệu `metrics` của bài trong Buffer: lượt xem, tương tác theo kênh, khung giờ, kiểu bài, top 5 bài), so với tuần trước (`--days 14`), rồi viết đề xuất giờ đăng và kiểu video vào `/mnt/project-files/auto-post/bao-cao/hieu-qua-tuan-<yyyy-mm-dd>.md`. Bài mới đăng dưới 24 giờ chưa đủ số liệu, không dùng để kết luận.
