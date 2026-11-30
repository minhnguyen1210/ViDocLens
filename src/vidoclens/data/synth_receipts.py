"""Synthetic Vietnamese receipts whose references come from the renderer (ADR-P5-006).

Pure Pillow; no model, OCR or teacher is called. Each reference answer is the exact text the
renderer drew and each evidence box is that text's glyph box pushed through the same warps as
the pixels. Fonts are local files pinned by SHA-256 in the registration; nothing is downloaded.
"""

import datetime as dt
import hashlib
import io
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from vidoclens.common.pilot import sha256
from vidoclens.data.images import canonical_image, pixel_sha256

GENERATOR = "synth_receipt_v1"
VIETNAMESE = "ăâđêôơưĂÂĐÊÔƠƯáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ"

# --- content vocabularies (fictitious; generic goods, no real merchants) -----------------
CATEGORIES = {
    "cafe": (
        ["Cà phê", "Coffee", "Cafe", "Quán cà phê"],
        "ly",
        [
            ("Cà phê sữa đá", 25, 45),
            ("Cà phê đen đá", 20, 39),
            ("Bạc xỉu", 29, 49),
            ("Trà đào cam sả", 35, 59),
            ("Trà sữa trân châu", 30, 55),
            ("Sinh tố bơ", 35, 60),
            ("Nước cam ép", 30, 50),
            ("Cacao nóng", 30, 45),
            ("Trà chanh mật ong", 20, 35),
            ("Matcha đá xay", 45, 65),
            ("Bánh croissant bơ", 25, 40),
            ("Sữa chua đá", 20, 35),
            ("Trà vải", 35, 50),
            ("Cà phê muối", 30, 45),
        ],
    ),
    "tap_hoa": (
        ["Tạp hóa", "Cửa hàng tạp hóa", "Tạp hóa cô"],
        "gói",
        [
            ("Mì gói tôm chua cay", 4, 7),
            ("Nước mắm cá cơm 500ml", 30, 48),
            ("Dầu ăn đậu nành 1L", 45, 62),
            ("Đường cát trắng 1kg", 22, 30),
            ("Gạo thơm 5kg", 120, 190),
            ("Trứng gà vỉ 10", 28, 38),
            ("Sữa tươi tiệt trùng 1L", 30, 38),
            ("Nước suối 500ml", 5, 8),
            ("Bột giặt 800g", 45, 60),
            ("Kem đánh răng 180g", 28, 38),
            ("Xà bông cục", 12, 22),
            ("Bia lon 330ml", 13, 19),
            ("Nước ngọt có ga 330ml", 9, 13),
            ("Bánh quy bơ", 20, 32),
            ("Nước rửa chén 750ml", 25, 38),
            ("Khăn giấy hộp", 18, 28),
        ],
    ),
    "sieu_thi_mini": (
        ["Siêu thị mini", "Mart", "Cửa hàng tiện lợi"],
        "cái",
        [
            ("Sữa chua uống 4 chai", 22, 30),
            ("Xúc xích tiệt trùng", 18, 32),
            ("Bánh mì sandwich", 15, 25),
            ("Táo nhập khẩu 1kg", 55, 95),
            ("Chuối già hương", 18, 30),
            ("Rau cải ngọt 500g", 12, 20),
            ("Thịt heo xay 300g", 38, 55),
            ("Cá basa phi lê", 45, 70),
            ("Nước tăng lực lon", 10, 15),
            ("Snack khoai tây", 10, 22),
            ("Kẹo cao su", 5, 12),
            ("Dầu gội 650ml", 95, 160),
            ("Giấy vệ sinh 10 cuộn", 55, 90),
            ("Nước giặt túi 2kg", 85, 140),
            ("Cơm nắm cá ngừ", 15, 22),
        ],
    ),
    "nha_hang": (
        ["Nhà hàng", "Quán nhậu", "Nhà hàng hải sản"],
        "phần",
        [
            ("Lẩu thái hải sản", 250, 420),
            ("Gà nướng muối ớt", 180, 290),
            ("Mực hấp gừng", 150, 260),
            ("Tôm sú nướng", 220, 380),
            ("Rau muống xào tỏi", 45, 75),
            ("Cơm chiên dương châu", 65, 110),
            ("Bò lúc lắc", 140, 220),
            ("Canh chua cá lóc", 95, 160),
            ("Gỏi ngó sen", 85, 140),
            ("Bia chai", 18, 28),
            ("Nước ngọt", 15, 25),
            ("Khăn lạnh", 2, 5),
            ("Đậu hũ chiên giòn", 45, 70),
        ],
    ),
    "quan_an": (
        ["Quán", "Bếp", "Quán ăn"],
        "tô",
        [
            ("Phở bò tái", 45, 75),
            ("Bún bò Huế", 45, 70),
            ("Cơm tấm sườn bì chả", 40, 65),
            ("Hủ tiếu Nam Vang", 45, 70),
            ("Bánh xèo", 35, 60),
            ("Bún chả", 40, 60),
            ("Mì Quảng gà", 40, 60),
            ("Bánh canh cua", 45, 75),
            ("Trà đá", 3, 6),
            ("Nước sâm", 10, 15),
            ("Chả giò", 30, 50),
            ("Bánh cuốn", 30, 45),
        ],
    ),
    "xang_dau": (["Cửa hàng xăng dầu", "Trạm xăng dầu", "CHXD số"], "lít", []),
    "nha_thuoc": (
        ["Nhà thuốc", "Quầy thuốc"],
        "hộp",
        [
            ("Paracetamol 500mg vỉ 10", 10, 25),
            ("Vitamin C 500mg", 35, 80),
            ("Siro ho thảo dược", 45, 95),
            ("Nước muối sinh lý", 4, 8),
            ("Khẩu trang y tế hộp 50", 35, 60),
            ("Băng keo cá nhân", 10, 25),
            ("Men tiêu hóa", 60, 120),
            ("Dầu gió xanh", 20, 35),
            ("Kem chống muỗi", 30, 55),
            ("Oresol gói", 3, 6),
            ("Nhiệt kế điện tử", 70, 150),
        ],
    ),
    "dien_may": (
        ["Điện máy", "Cửa hàng điện máy", "Điện tử"],
        "cái",
        [
            ("Nồi cơm điện 1,8L", 590, 1490),
            ("Quạt đứng", 450, 990),
            ("Bàn ủi hơi nước", 290, 690),
            ("Ấm siêu tốc 1,7L", 190, 450),
            ("Ổ cắm điện 6 lỗ", 95, 220),
            ("Bóng đèn LED 12W", 35, 75),
            ("Pin AA vỉ 4", 25, 55),
            ("Tai nghe có dây", 90, 250),
            ("Cáp sạc USB-C", 60, 150),
            ("Máy sấy tóc", 250, 590),
        ],
    ),
    "tiem_banh": (
        ["Tiệm bánh", "Bakery", "Lò bánh"],
        "cái",
        [
            ("Bánh mì bơ tỏi", 15, 25),
            ("Bánh bông lan trứng muối", 35, 60),
            ("Bánh su kem hộp 6", 30, 50),
            ("Bánh tiramisu", 35, 55),
            ("Bánh kem bắp", 25, 45),
            ("Bánh flan", 10, 18),
            ("Bánh pía", 20, 35),
            ("Bánh mì hoa cúc", 45, 85),
            ("Bánh cookie hạnh nhân", 40, 70),
        ],
    ),
    "thoi_trang": (
        ["Shop", "Thời trang", "Cửa hàng thời trang"],
        "cái",
        [
            ("Áo thun cổ tròn", 120, 250),
            ("Quần jean nữ", 290, 490),
            ("Áo sơ mi tay dài", 220, 390),
            ("Váy hoa nhí", 250, 450),
            ("Nón lưỡi trai", 90, 180),
            ("Thắt lưng da", 150, 320),
            ("Vớ cổ ngắn", 20, 40),
            ("Túi tote vải", 80, 160),
        ],
    ),
}
FUELS = [("Xăng RON 95-III", 22, 26), ("Xăng E5 RON 92-II", 20, 24), ("Dầu DO 0,05S-II", 18, 22)]
GTGT_ITEMS = [
    ("Giấy in A4 80gsm", "ram", 65, 95),
    ("Mực in laser", "hộp", 450, 950),
    ("Bút bi xanh", "hộp", 45, 80),
    ("Bìa hồ sơ", "cái", 3, 8),
    ("Dịch vụ vệ sinh văn phòng", "tháng", 2500, 6000),
    ("Nước uống bình 19L", "bình", 55, 75),
    ("Bàn làm việc", "cái", 1200, 2900),
    ("Ghế xoay văn phòng", "cái", 850, 1900),
    ("Phí vận chuyển", "chuyến", 150, 450),
    ("Dịch vụ bảo trì máy lạnh", "lần", 300, 800),
]
NAME_WORDS = [
    "Hoa Sen",
    "Minh Châu",
    "An Phú",
    "Bình Minh",
    "Sao Mai",
    "Hạnh Phúc",
    "Phú Quý",
    "Thành Đạt",
    "Mộc Lan",
    "Gió Biển",
    "Lá Xanh",
    "Hồng Hà",
    "Thiên Phúc",
    "Kim Ngân",
    "Phương Nam",
    "Tân Tiến",
    "Hải Âu",
    "Ngọc Lan",
    "Trúc Xanh",
    "Bảo An",
    "Việt Hưng",
    "Hòa Bình",
    "Mây Trắng",
    "Cây Me",
    "Góc Phố",
    "Nhà Mình",
    "Ba Lá",
    "Đồng Xanh",
    "Mai Anh",
    "Hoàng Gia",
    "Tâm An",
    "Sông Hàn",
    "Ánh Dương",
    "Phố Cũ",
    "Mùa Thu",
]
STREETS = [
    "Nguyễn Trãi",
    "Lê Lợi",
    "Trần Hưng Đạo",
    "Hai Bà Trưng",
    "Lý Thường Kiệt",
    "Phan Đình Phùng",
    "Võ Văn Tần",
    "Nguyễn Văn Cừ",
    "Điện Biên Phủ",
    "Cách Mạng Tháng Tám",
    "Lê Duẩn",
    "Hoàng Diệu",
    "Bạch Đằng",
    "Trần Phú",
    "Quang Trung",
    "Hùng Vương",
    "Ngô Quyền",
    "Nguyễn Du",
    "Lê Văn Sỹ",
    "Phạm Văn Đồng",
    "Huỳnh Tấn Phát",
    "Tô Hiến Thành",
]
PLACES = [
    ("Q. 1", "TP. Hồ Chí Minh"),
    ("Q. 3", "TP. Hồ Chí Minh"),
    ("Q. Bình Thạnh", "TP. HCM"),
    ("Q. Tân Bình", "TP. HCM"),
    ("TP. Thủ Đức", "TP. Hồ Chí Minh"),
    ("Q. Gò Vấp", "TP. HCM"),
    ("Q. Cầu Giấy", "Hà Nội"),
    ("Q. Đống Đa", "Hà Nội"),
    ("Q. Hai Bà Trưng", "Hà Nội"),
    ("Q. Hải Châu", "Đà Nẵng"),
    ("Q. Sơn Trà", "Đà Nẵng"),
    ("Q. Ninh Kiều", "Cần Thơ"),
    ("Q. Lê Chân", "Hải Phòng"),
    ("TP. Nha Trang", "Khánh Hòa"),
    ("TP. Đà Lạt", "Lâm Đồng"),
    ("TP. Vũng Tàu", "Bà Rịa - Vũng Tàu"),
    ("TP. Biên Hòa", "Đồng Nai"),
    ("TP. Huế", "Thừa Thiên Huế"),
]
FAMILY = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Võ", "Đặng", "Bùi", "Đỗ"]
MIDDLE = ["Văn", "Thị", "Minh", "Ngọc", "Thanh", "Đức", "Thu", "Gia", "Quốc", "Bảo", "Khánh"]
GIVEN = [
    "An",
    "Bình",
    "Châu",
    "Dung",
    "Giang",
    "Hà",
    "Hải",
    "Hạnh",
    "Hiếu",
    "Hoa",
    "Hùng",
    "Khoa",
    "Lan",
    "Linh",
    "Long",
    "Mai",
    "Nam",
    "Ngân",
    "Phong",
    "Phúc",
    "Quân",
    "Tâm",
    "Thảo",
    "Trang",
    "Tuấn",
    "Vy",
    "Yến",
]
PAYMENTS = ["Tiền mặt", "Thẻ ngân hàng", "Chuyển khoản", "Ví điện tử", "Quét mã QR"]
LABELS = {
    "title": [
        "HÓA ĐƠN BÁN HÀNG",
        "PHIẾU THANH TOÁN",
        "HÓA ĐƠN THANH TOÁN",
        "PHIẾU TÍNH TIỀN",
        "HÓA ĐƠN BÁN LẺ",
        "BILL",
    ],
    "invoice": ["Số HĐ:", "Hóa đơn số:", "Số phiếu:", "Mã HĐ:", "Số CT:"],
    "date": ["Ngày:", "Ngày bán:", "Thời gian:", "Ngày in:"],
    "time": ["Giờ:", "Lúc:", "Giờ in:"],
    "cashier": ["Thu ngân:", "NV:", "Nhân viên:", "Người bán:"],
    "table": ["Bàn:", "Bàn số:"],
    "subtotal": ["Tạm tính", "Thành tiền", "Cộng tiền hàng", "Tổng tiền hàng"],
    "discount": ["Giảm giá", "Chiết khấu", "Khuyến mãi"],
    "vat": ["VAT {r}%", "Thuế GTGT {r}%", "Thuế VAT ({r}%)"],
    "total": ["TỔNG CỘNG", "Tổng cộng", "TỔNG TIỀN", "Tổng thanh toán", "THANH TOÁN"],
    "cash": ["Tiền khách đưa", "Khách đưa", "Khách trả"],
    "change": ["Tiền thối lại", "Trả lại khách", "Tiền thừa"],
    "payment": ["Hình thức TT:", "Thanh toán:", "PTTT:"],
    "footer": [
        "Cảm ơn quý khách!",
        "Hẹn gặp lại quý khách!",
        "Xin cảm ơn và hẹn gặp lại!",
        "Hàng mua rồi xin miễn đổi trả",
        "Giữ hóa đơn để đổi hàng trong 3 ngày",
    ],
}
SEPARATORS = ["-", "=", "*", ".", "line"]

# --- question templates (registered) ------------------------------------------------------
# field -> (question_type, [phrasings]); {ctx} is an optional qualifier, {item}/{unit}/{price}.
QUESTIONS = {
    "merchant": (
        "Object",
        [
            "Tên cửa hàng in trên hóa đơn là gì?",
            "Hóa đơn{ctx} là của cửa hàng nào?",
            "Cửa hàng bán hàng{ctx} có tên là gì?",
        ],
    ),
    "address": (
        "Location",
        ["Địa chỉ của cửa hàng{ctx} là gì?", "Cửa hàng{ctx} nằm ở địa chỉ nào?"],
    ),
    "date": (
        "Time",
        ["Hóa đơn{ctx} được xuất vào ngày nào?", "Ngày in trên hóa đơn{ctx} là ngày nào?"],
    ),
    "time": (
        "Time",
        ["Hóa đơn{ctx} được in lúc mấy giờ?", "Khách thanh toán{ctx} vào lúc mấy giờ?"],
    ),
    "invoice": ("Other", ["Số hóa đơn là gì?", "Mã số của hóa đơn{ctx} là gì?"]),
    "total": (
        "Quantity",
        [
            "Tổng số tiền khách phải thanh toán{ctx} là bao nhiêu?",
            "Tổng tiền của hóa đơn{ctx} là bao nhiêu?",
        ],
    ),
    "subtotal": ("Quantity", ["Tổng tiền hàng trước khi giảm giá và thuế{ctx} là bao nhiêu?"]),
    "discount": (
        "Quantity",
        ["Khách được giảm giá bao nhiêu tiền{ctx}?", "Số tiền chiết khấu{ctx} là bao nhiêu?"],
    ),
    "vat": ("Quantity", ["Tiền thuế VAT{ctx} là bao nhiêu?"]),
    "vat_rate": ("Quantity", ["Thuế suất GTGT áp dụng{ctx} là bao nhiêu phần trăm?"]),
    "cash": (
        "Quantity",
        [
            "Khách hàng đã đưa bao nhiêu tiền{ctx}?",
            "Số tiền khách đưa cho thu ngân{ctx} là bao nhiêu?",
        ],
    ),
    "change": ("Quantity", ["Tiền thối lại cho khách{ctx} là bao nhiêu?"]),
    "payment": ("Manner", ["Hóa đơn{ctx} được thanh toán bằng hình thức nào?"]),
    "cashier": ("Person", ["Nhân viên thu ngân{ctx} là ai?", "Ai là người bán hàng{ctx}?"]),
    "table": ("Location", ["Khách ngồi ở bàn số mấy{ctx}?"]),
    "item_price": (
        "Quantity",
        ["{item} có đơn giá bao nhiêu?", "Giá một {unit} {item}{ctx} là bao nhiêu?"],
    ),
    "item_amount": ("Quantity", ["Khách phải trả bao nhiêu tiền cho {item}{ctx}?"]),
    "item_qty": (
        "Quantity",
        ["Khách đã mua bao nhiêu {unit} {item}{ctx}?", "Số lượng {item}{ctx} là bao nhiêu?"],
    ),
    "item_by_price": ("Object", ["Mặt hàng nào{ctx} có đơn giá {price}?"]),
    "first_item": ("Object", ["Mặt hàng đầu tiên trong hóa đơn{ctx} là gì?"]),
    "pump": ("Other", ["Hóa đơn{ctx} được bơm tại vòi số mấy?"]),
}
UNANSWERABLE = {
    "cash": "cash",
    "change": "change",
    "cashier": "cashier",
    "table": "table",
    "discount": "discount",
    "vat": "vat",
    "time": "time",
    "invoice": "invoice",
}


def load_registration(path: Path) -> dict:
    registration = json.loads(path.read_text(encoding="utf-8"))
    if (
        registration.get("protocol") != "reference_ood_registration_v1"
        or registration.get("registered_before_model_evaluation") is not True
        or registration.get("test_or_ood_tuning_allowed") is not False
    ):
        raise ValueError("invalid reference OOD registration")
    return registration


class Fonts:
    """Registered fonts only; every file is hash-checked and must cover Vietnamese."""

    def __init__(self, config: dict):
        self.dir = Path(config["font_dir"])
        self.files = {}
        for family, styles in config["fonts"].items():
            for style, (name, checksum) in styles.items():
                path = self.dir / name
                if sha256(path) != checksum:
                    raise ValueError(f"font changed: {name}")
                self.files[(family, style)] = path
        self.cache = {}
        for family in config["fonts"]:
            for style in ("regular", "bold"):
                font = self.get(family, style, 28)
                missing = [c for c in VIETNAMESE + "₫%" if _glyph_missing(font, c)]
                if missing:
                    raise ValueError(f"font {family}/{style} lacks Vietnamese glyphs")
        self.families = sorted(config["fonts"])

    def get(self, family, style, size):
        key = (family, style, size)
        if key not in self.cache:
            self.cache[key] = ImageFont.truetype(str(self.files[(family, style)]), size)
        return self.cache[key]


def _glyph_missing(font, char):
    def draw(c):
        im = Image.new("L", (64, 64))
        ImageDraw.Draw(im).text((8, 8), c, font=font, fill=255)
        return im.tobytes()

    return draw(char) in {draw(""), draw("\U0010fffd")}


# --- content ------------------------------------------------------------------------------
def _money(value, style):
    text = f"{value:,}".replace(",", style["sep"])
    return text + style["suffix"]


def _bare(text, style):
    return text[: -len(style["suffix"])] if style["suffix"] else text


def _name(rng):
    return f"{rng.choice(FAMILY)} {rng.choice(MIDDLE)} {rng.choice(GIVEN)}"


def _round(value, step):
    return max(step, int(round(value / step)) * step)


def read_vnd(n: int) -> str:
    """Vietnamese reading of an amount for e-invoice footers (rendered, never questioned)."""
    digits = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"]

    def three(x, full):
        h, t, u = x // 100, x // 10 % 10, x % 10
        words = []
        if full or h:
            words += [digits[h], "trăm"]
        if t == 0 and u and (full or h):
            words.append("linh")
        elif t == 1:
            words.append("mười")
        elif t > 1:
            words += [digits[t], "mươi"]
        if u:
            words.append("mốt" if u == 1 and t > 1 else "lăm" if u == 5 and t > 0 else digits[u])
        return words

    if n == 0:
        return "Không đồng"
    groups, units = [], ["", "nghìn", "triệu", "tỷ"]
    while n:
        groups.append(n % 1000)
        n //= 1000
    words = []
    for i in range(len(groups) - 1, -1, -1):
        if groups[i]:
            words += three(groups[i], i != len(groups) - 1) + ([units[i]] if units[i] else [])
    text = " ".join(words) + " đồng"
    return text[0].upper() + text[1:]


def make_content(rng, category, a4):
    style = {
        "sep": rng.choice([".", ","]),
        "suffix": rng.choice(["", "", "đ", " đ", " VND", "₫"]),
    }
    when = dt.datetime(2025, 1, 1) + dt.timedelta(
        days=rng.randrange(669), minutes=rng.randrange(6 * 60, 23 * 60)
    )
    place = rng.choice(PLACES)
    content = {
        "category": category,
        "style": style,
        "merchant_word": rng.choice(NAME_WORDS),
        "address": f"{rng.randrange(1, 399)} {rng.choice(STREETS)}, P. {rng.randrange(1, 16)}, "
        f"{place[0]}, {place[1]}",
        "phone": f"0{rng.choice(['28', '24', '236', '292', '225', '258'])} "
        f"{rng.randrange(10, 99)}xx x{rng.randrange(100, 999)}",
        "date_format": rng.choice(["%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%Y-%m-%d"]),
        "time_format": rng.choice(["%H:%M", "%H:%M:%S"]),
        "when": when,
        "invoice": rng.choice(
            [
                f"HD{when:%y%m%d}-{rng.randrange(1, 9999):04d}",
                f"{rng.randrange(1, 999999):06d}",
                f"POS{rng.randrange(10**7, 10**8)}",
                f"#{rng.randrange(1000, 99999)}",
            ]
        ),
        "cashier": _name(rng) if rng.random() < 0.6 else f"TN{rng.randrange(1, 20):02d}",
        "payment": rng.choice(PAYMENTS),
    }
    if a4:
        prefix = rng.choice(["CÔNG TY TNHH", "CÔNG TY CỔ PHẦN", "CÔNG TY TNHH MTV"])
        content["merchant"] = f"{prefix} {content['merchant_word'].upper()}"
        picks = rng.sample(GTGT_ITEMS, rng.randrange(1, 6))
        items = []
        for name, unit, lo, hi in picks:
            price = _round(rng.uniform(lo, hi) * 1000, 1000)
            qty = rng.randrange(1, 12)
            items.append(
                {"name": name, "unit": unit, "qty": str(qty), "price": price, "amount": price * qty}
            )
        content.update(
            items=items,
            vat_rate=rng.choice([8, 10]),
            discount_pct=0,
            buyer=_name(rng),
            serial=f"1C{when:%y}T{rng.choice('ABCDEFGH')}{rng.choice('ABCDEFGH')}",
            number=f"{rng.randrange(1, 9999999):07d}",
            tax_code=f"0{rng.randrange(10**8, 10**9)}",
        )
        style["suffix"] = ""
    elif category == "xang_dau":
        prefix = rng.choice(CATEGORIES[category][0])
        content["merchant"] = (
            f"{prefix} {rng.randrange(1, 99)}"
            if prefix == "CHXD số"
            else f"{prefix} {content['merchant_word']}"
        )
        name, lo, hi = rng.choice(FUELS)
        price = _round(rng.uniform(lo, hi) * 1000, 10)
        liters = round(rng.uniform(1.5, 45.0), 3)
        amount = _round(liters * price, 1)
        content.update(
            items=[
                {
                    "name": name,
                    "unit": "lít",
                    "qty": f"{liters:.3f}".replace(".", ","),
                    "price": price,
                    "amount": amount,
                }
            ],
            pump=str(rng.randrange(1, 12)),
            vat_rate=0,
            discount_pct=0,
        )
    else:
        prefixes, unit, catalog = CATEGORIES[category]
        content["merchant"] = f"{rng.choice(prefixes)} {content['merchant_word']}"
        picks = rng.sample(catalog, min(len(catalog), rng.randrange(1, 9)))
        items = []
        for name, lo, hi in picks:
            price = _round(rng.uniform(lo, hi) * 1000, 500 if hi < 100 else 1000)
            qty = rng.choice([1, 1, 1, 2, 2, 3, 4, 5])
            items.append(
                {"name": name, "unit": unit, "qty": str(qty), "price": price, "amount": price * qty}
            )
        content.update(
            items=items,
            vat_rate=rng.choice([0, 0, 0, 8, 10]),
            discount_pct=rng.choice([0, 0, 0, 5, 10, 15, 20]),
            table=str(rng.randrange(1, 40))
            if category in {"nha_hang", "quan_an", "cafe"} and rng.random() < 0.7
            else None,
        )
    subtotal = sum(i["amount"] for i in content["items"])
    discount = (
        _round(subtotal * content["discount_pct"] / 100, 100) if content["discount_pct"] else 0
    )
    vat = _round((subtotal - discount) * content["vat_rate"] / 100, 1) if content["vat_rate"] else 0
    total = subtotal - discount + vat
    cash = None
    if content["payment"] == "Tiền mặt" and not a4 and rng.random() < 0.8:
        step = rng.choice([10000, 50000, 100000, 500000])
        cash = int(math.ceil(total / step) * step)
        if cash == total and rng.random() < 0.6:
            cash += step
    content.update(
        subtotal=subtotal,
        discount=discount,
        vat=vat,
        total=total,
        cash=cash,
        change=(cash - total) if cash is not None else None,
    )
    return content


# --- layout -------------------------------------------------------------------------------
class Layout:
    """Lines of positioned segments on a paper; records the glyph box of every field span."""

    def __init__(self, width, margin, fonts, family, base, rng):
        self.width, self.margin, self.fonts, self.family, self.base = (
            width,
            margin,
            fonts,
            family,
            base,
        )
        self.rng = rng
        self.inner = width - 2 * margin
        self.lines = []  # (height, [(x, text, font, field)])
        self.fields = {}
        self.overflow = set()  # fields whose glyphs leave the paper or collide with a column

    def font(self, role):
        size = {
            "title": int(self.base * 1.45),
            "big": int(self.base * 1.2),
            "small": int(self.base * 0.85),
        }.get(role, self.base)
        bold = role in {"title", "big", "bold"}
        return self.fonts.get(self.family, "bold" if bold else "regular", size)

    def text_width(self, text, role):
        return self.font(role).getlength(text)

    def wrap(self, text, role, width):
        words, lines, current = text.split(), [], ""
        for word in words:
            trial = f"{current} {word}".strip()
            if current and self.text_width(trial, role) > width:
                lines.append(current)
                current = word
            else:
                current = trial
        if current:
            lines.append(current)
        return lines

    def line(self, *segments, gap=0.25):
        """segment = (text, x_fraction | None, anchor 'l'|'r'|'c', role, field | None)."""
        placed, cursor, height = [], self.margin, 0
        for text, frac, anchor, role, field in segments:
            font = self.font(role)
            w = font.getlength(text)
            if frac is None:
                x = cursor + (self.text_width(" ", role) if placed else 0)
            else:
                at = self.margin + frac * self.inner
                x = at if anchor == "l" else at - w if anchor == "r" else at - w / 2
            cursor = x + w
            ascent, descent = font.getmetrics()
            height = max(height, ascent + descent)
            placed.append((x, text, font, field))
        spans = sorted((x, x + font.getlength(text), field) for x, text, font, field in placed)
        bad = any(a[1] + 4 > b[0] for a, b in zip(spans, spans[1:], strict=False)) or any(
            x0 < self.margin / 2 or x1 > self.width - self.margin / 2 for x0, x1, _ in spans
        )
        if bad:
            self.overflow |= {f for _, _, f in spans if f}
        self.lines.append((int(height * (1 + gap)), placed))

    def wrapped(self, text, role, field=None, anchor="l", frac=0.0, width=1.0):
        for part in self.wrap(text, role, self.inner * width):
            self.line((part, frac if anchor != "c" else 0.5, anchor, role, field))

    def rule(self, kind):
        if kind == "line":
            self.lines.append((max(6, self.base // 2), [(None, "RULE", None, None)]))
        else:
            font = self.font("regular")
            count = int(self.inner / max(1, font.getlength(kind)))
            self.line((kind * count, 0.0, "l", "regular", None), gap=0.05)

    def space(self, factor=0.5):
        self.lines.append((int(self.base * factor), []))

    def render(self, paper, ink, min_height=0):
        top = self.margin
        height = top + sum(h for h, _ in self.lines) + self.margin
        image = Image.new("RGB", (self.width, max(height, min_height)), paper)
        draw = ImageDraw.Draw(image)
        y = top
        for h, placed in self.lines:
            for x, text, font, field in placed:
                if text == "RULE" and font is None:
                    draw.line(
                        (self.margin, y + h // 2, self.width - self.margin, y + h // 2),
                        fill=ink,
                        width=2,
                    )
                    continue
                draw.text((x, y), text, font=font, fill=ink)
                if field:
                    left, upper, right, lower = font.getbbox(text)
                    box = (x + left - 2, y + upper - 2, x + right + 2, y + lower + 2)
                    self.fields.setdefault(field, []).append((text, box))
            y += h
        return image


def _barcode(image, rng, ink, margin):
    draw = ImageDraw.Draw(image)
    w, h = image.size
    x, top, bottom = w * 0.2, h - margin - 60, h - margin - 10
    while x < w * 0.8:
        width = rng.choice([1, 2, 2, 3, 4])
        if rng.random() < 0.55:
            draw.rectangle((x, top, x + width, bottom), fill=ink)
        x += width + rng.choice([1, 2, 3])


def build_receipt(content, fonts, rng, paper_kind):
    """Lays out once; a layout with colliding/overflowing text is rebuilt as a stack table."""
    width = {"58mm": 420, "80mm": 600, "A4": 1240}[paper_kind]
    base = {"58mm": 19, "80mm": 22, "A4": 24}[paper_kind] + rng.randrange(-1, 3)
    family = rng.choice(fonts.families)
    margin = {"58mm": 18, "80mm": 26, "A4": 80}[paper_kind]
    s = content["style"]
    sep = rng.choice(SEPARATORS)
    table = "stack" if paper_kind == "58mm" else rng.choice(["stack", "row", "table"])
    header = rng.choice(["center", "left"])
    info = rng.choice(["inline", "right"])
    state = rng.getstate()
    layout, template, min_height = _compose(
        content, fonts, rng, paper_kind, width, base, family, margin, s, sep, table, header, info
    )
    if layout.overflow and paper_kind != "A4" and table != "stack":
        rng.setstate(state)
        layout, template, min_height = _compose(
            content,
            fonts,
            rng,
            paper_kind,
            width,
            base,
            family,
            margin,
            s,
            sep,
            "stack",
            header,
            info,
        )
    thermal = paper_kind != "A4"
    paper = (
        (rng.randrange(244, 256), rng.randrange(244, 256), rng.randrange(236, 252))
        if thermal
        else (252, 252, 250)
    )
    ink_level = rng.randrange(15, 70)
    ink = (ink_level, ink_level, ink_level + rng.randrange(0, 15))
    image = layout.render(paper, ink, min_height)
    if paper_kind != "A4" and layout.lines and layout.lines[-1][0] >= int(layout.base * 3):
        _barcode(image, rng, ink, layout.margin)
    return image, layout.fields, template, family, layout.overflow


def _compose(
    content, fonts, rng, paper_kind, width, base, family, margin, s, sep, table, header, info
):
    layout = Layout(width, margin, fonts, family, base, rng)
    if paper_kind == "A4":
        template = "gtgt_a4"
        _gtgt(layout, content, rng, s)
        min_height = int(width * 1.414)
    else:
        template = f"{paper_kind}:{header}:{info}:{table}"
        _header(layout, content, rng, header)
        layout.rule(sep)
        title = rng.choice(LABELS["title"])
        layout.line((title, 0.5, "c", "big", None))
        _info(layout, content, rng, info)
        layout.rule(sep)
        _items(layout, content, rng, table, s)
        layout.rule(sep)
        _totals(layout, content, rng, s)
        layout.rule(sep)
        for text in rng.sample(LABELS["footer"], rng.randrange(1, 3)):
            layout.line((text, 0.5, "c", "small", None))
        if rng.random() < 0.4:
            layout.space(4.0)
        min_height = 0
    return layout, template, min_height


def _header(layout, content, rng, header):
    frac, anchor = (0.5, "c") if header == "center" else (0.0, "l")
    name = content["merchant"].upper() if rng.random() < 0.5 else content["merchant"]
    for part in layout.wrap(name, "title", layout.inner):
        layout.line((part, frac, anchor, "title", "merchant"))
    content["merchant_printed"] = name
    for part in layout.wrap(content["address"], "small", layout.inner):
        layout.line((part, frac, anchor, "small", "address"))
    if rng.random() < 0.7:
        layout.line(("ĐT: " + content["phone"], frac, anchor, "small", None))


def _kv(layout, label, value, field, mode, role="regular"):
    if mode == "right":
        layout.line((label, 0.0, "l", role, None), (value, 1.0, "r", role, field))
    else:
        layout.line((label, 0.0, "l", role, None), (value, None, "l", role, field))


def _info(layout, content, rng, mode):
    when = content["when"]
    content["date_printed"] = when.strftime(content["date_format"])
    content["time_printed"] = when.strftime(content["time_format"])
    content["printed"] = set()
    if rng.random() < 0.85:
        _kv(layout, rng.choice(LABELS["invoice"]), content["invoice"], "invoice", mode)
        content["printed"].add("invoice")
    if rng.random() < 0.5:
        layout.line(
            (rng.choice(LABELS["date"]), 0.0, "l", "regular", None),
            (content["date_printed"], None, "l", "regular", "date"),
            (content["time_printed"], None, "l", "regular", "time"),
        )
        content["printed"] |= {"date", "time"}
    else:
        _kv(layout, rng.choice(LABELS["date"]), content["date_printed"], "date", mode)
        content["printed"].add("date")
        if rng.random() < 0.8:
            _kv(layout, rng.choice(LABELS["time"]), content["time_printed"], "time", mode)
            content["printed"].add("time")
    if content.get("table"):
        _kv(layout, rng.choice(LABELS["table"]), content["table"], "table", mode)
        content["printed"].add("table")
    if content.get("pump"):
        _kv(layout, "Vòi bơm:", content["pump"], "pump", mode)
        content["printed"].add("pump")
    if rng.random() < 0.65:
        _kv(layout, rng.choice(LABELS["cashier"]), content["cashier"], "cashier", mode)
        content["printed"].add("cashier")


def _items(layout, content, rng, table, s):
    upper = rng.random() < 0.3
    for i, item in enumerate(content["items"]):
        item["price_printed"] = _money(item["price"], s)
        item["amount_printed"] = _money(item["amount"], s)
        item["name_printed"] = item["name"].upper() if upper else item["name"]
    if table == "table":
        layout.line(
            ("Tên hàng", 0.0, "l", "bold", None),
            ("SL", 0.55, "r", "bold", None),
            ("Đ.giá", 0.77, "r", "bold", None),
            ("T.tiền", 1.0, "r", "bold", None),
        )
    for i, item in enumerate(content["items"]):
        name, qty = item["name_printed"], item["qty"]
        if table == "stack":
            layout.wrapped(name, "regular", f"item:{i}:name")
            layout.line(
                (qty, 0.04, "l", "regular", f"item:{i}:qty"),
                ("x", None, "l", "regular", None),
                (item["price_printed"], None, "l", "regular", f"item:{i}:price"),
                (item["amount_printed"], 1.0, "r", "regular", f"item:{i}:amount"),
            )
        else:
            name_width = 0.42 if table == "table" else 0.48
            parts = layout.wrap(name, "regular", layout.inner * name_width)
            if table == "row":
                layout.line(
                    (parts[0], 0.0, "l", "regular", f"item:{i}:name"),
                    (qty, 0.58, "r", "regular", f"item:{i}:qty"),
                    (item["amount_printed"], 1.0, "r", "regular", f"item:{i}:amount"),
                )
                for part in parts[1:]:
                    layout.line((part, 0.0, "l", "regular", f"item:{i}:name"))
                layout.line(
                    ("@", 0.06, "l", "small", None),
                    (item["price_printed"], None, "l", "small", f"item:{i}:price"),
                )
            else:
                layout.line(
                    (parts[0], 0.0, "l", "regular", f"item:{i}:name"),
                    (qty, 0.55, "r", "regular", f"item:{i}:qty"),
                    (item["price_printed"], 0.77, "r", "regular", f"item:{i}:price"),
                    (item["amount_printed"], 1.0, "r", "regular", f"item:{i}:amount"),
                )
                for part in parts[1:]:
                    layout.line((part, 0.0, "l", "regular", f"item:{i}:name"))


def _totals(layout, content, rng, s):
    printed = content["printed"]
    if content["discount"] or content["vat"]:
        layout.line(
            (rng.choice(LABELS["subtotal"]), 0.0, "l", "regular", None),
            (_money(content["subtotal"], s), 1.0, "r", "regular", "subtotal"),
        )
        printed.add("subtotal")
    if content["discount"]:
        label = rng.choice(LABELS["discount"]) + f" ({content['discount_pct']}%)"
        layout.line(
            (label, 0.0, "l", "regular", None),
            (_money(content["discount"], s), 1.0, "r", "regular", "discount"),
        )
        printed.add("discount")
    if content["vat"]:
        layout.line(
            (rng.choice(LABELS["vat"]).format(r=content["vat_rate"]), 0.0, "l", "regular", None),
            (_money(content["vat"], s), 1.0, "r", "regular", "vat"),
        )
        printed.add("vat")
    layout.line(
        (rng.choice(LABELS["total"]), 0.0, "l", "big", None),
        (_money(content["total"], s), 1.0, "r", "big", "total"),
    )
    printed.add("total")
    if rng.random() < 0.75:
        _kv(layout, rng.choice(LABELS["payment"]), content["payment"], "payment", "right")
        printed.add("payment")
    if content["cash"] is not None:
        layout.line(
            (rng.choice(LABELS["cash"]), 0.0, "l", "regular", None),
            (_money(content["cash"], s), 1.0, "r", "regular", "cash"),
        )
        layout.line(
            (rng.choice(LABELS["change"]), 0.0, "l", "regular", None),
            (_money(content["change"], s), 1.0, "r", "regular", "change"),
        )
        printed |= {"cash", "change"}


def _gtgt(layout, content, rng, s):
    content["printed"] = {"invoice", "date", "payment", "subtotal", "vat", "vat_rate", "total"}
    layout.line(("HÓA ĐƠN GIÁ TRỊ GIA TĂNG", 0.5, "c", "title", None))
    layout.line(("(Bản thể hiện của hóa đơn điện tử)", 0.5, "c", "small", None))
    months = content["when"]
    content["date_printed"] = f"{months.day:02d} tháng {months.month:02d} năm {months.year}"
    layout.line(
        ("Ngày", 0.5 - 0.17, "l", "regular", None),
        (content["date_printed"], None, "l", "regular", "date"),
    )
    layout.line(
        ("Ký hiệu:", 0.70, "l", "regular", None), (content["serial"], None, "l", "regular", None)
    )
    content["invoice"] = content["number"]
    layout.line(
        ("Số:", 0.70, "l", "regular", None), (content["number"], None, "l", "bold", "invoice")
    )
    layout.rule("line")
    layout.line(
        ("Đơn vị bán hàng:", 0.0, "l", "regular", None),
        (content["merchant"], None, "l", "bold", "merchant"),
    )
    content["merchant_printed"] = content["merchant"]
    layout.line(
        ("Mã số thuế:", 0.0, "l", "regular", None),
        (content["tax_code"], None, "l", "regular", None),
    )
    for k, part in enumerate(layout.wrap(content["address"], "regular", layout.inner * 0.8)):
        layout.line(
            *([("Địa chỉ:", 0.0, "l", "regular", None)] if k == 0 else []),
            (part, 0.16, "l", "regular", "address"),
        )
    layout.line(
        ("Họ tên người mua hàng:", 0.0, "l", "regular", None),
        (content["buyer"], None, "l", "regular", None),
    )
    pay = rng.choice(["TM/CK", "Chuyển khoản", "Tiền mặt"])
    content["payment"] = pay
    layout.line(
        ("Hình thức thanh toán:", 0.0, "l", "regular", None), (pay, None, "l", "regular", "payment")
    )
    layout.rule("line")
    layout.line(
        ("STT", 0.0, "l", "bold", None),
        ("Tên hàng hóa, dịch vụ", 0.07, "l", "bold", None),
        ("ĐVT", 0.47, "l", "bold", None),
        ("Số lượng", 0.68, "r", "bold", None),
        ("Đơn giá", 0.82, "r", "bold", None),
        ("Thành tiền", 1.0, "r", "bold", None),
    )
    for i, item in enumerate(content["items"]):
        item["price_printed"] = _money(item["price"], s)
        item["amount_printed"] = _money(item["amount"], s)
        item["name_printed"] = item["name"]
        layout.line(
            (str(i + 1), 0.0, "l", "regular", None),
            (item["name"], 0.07, "l", "regular", f"item:{i}:name"),
            (item["unit"], 0.47, "l", "regular", None),
            (item["qty"], 0.68, "r", "regular", f"item:{i}:qty"),
            (item["price_printed"], 0.82, "r", "regular", f"item:{i}:price"),
            (item["amount_printed"], 1.0, "r", "regular", f"item:{i}:amount"),
        )
    layout.rule("line")
    content["vat_rate_printed"] = f"{content['vat_rate']}%"
    layout.line(
        ("Cộng tiền hàng:", 0.45, "l", "regular", None),
        (_money(content["subtotal"], s), 1.0, "r", "regular", "subtotal"),
    )
    layout.line(
        ("Thuế suất GTGT:", 0.45, "l", "regular", None),
        (content["vat_rate_printed"], 1.0, "r", "regular", "vat_rate"),
    )
    layout.line(
        ("Tiền thuế GTGT:", 0.45, "l", "regular", None),
        (_money(content["vat"], s), 1.0, "r", "regular", "vat"),
    )
    layout.line(
        ("Tổng cộng tiền thanh toán:", 0.45, "l", "bold", None),
        (_money(content["total"], s), 1.0, "r", "bold", "total"),
    )
    layout.wrapped("Số tiền viết bằng chữ: " + read_vnd(content["total"]) + ".", "regular")
    layout.space(1.0)
    layout.line(
        ("Người mua hàng", 0.2, "c", "bold", None), ("Người bán hàng", 0.8, "c", "bold", None)
    )
    layout.line(
        ("(Ký, ghi rõ họ tên)", 0.2, "c", "small", None), ("(Ký điện tử)", 0.8, "c", "small", None)
    )


# --- questions ----------------------------------------------------------------------------
def make_questions(content, fields, rng, config):
    s = content["style"]

    def ctx(kind, phrasing):
        """Qualifier never names the asked field; invoice numbers only follow 'hóa đơn'."""
        options = [] if kind in {"merchant", "address"} else [f" tại {content['merchant_printed']}"]
        if kind != "invoice" and "invoice" in content["printed"] and "óa đơn{ctx}" in phrasing:
            options.append(f" số {content['invoice']}")
        if options and rng.random() < config["context_qualifier_probability"]:
            return rng.choice(options)
        return ""

    def answer(field, money=False):
        spans = fields[field]
        text = " ".join(t for t, _ in spans)
        answers = [text]
        if money and s["suffix"] and text.endswith(s["suffix"]):
            answers.append(_bare(text, s))
        return answers, [b for _, b in spans]

    candidates = []
    for field in (
        "merchant",
        "address",
        "date",
        "time",
        "invoice",
        "total",
        "subtotal",
        "discount",
        "vat",
        "vat_rate",
        "cash",
        "change",
        "payment",
        "cashier",
        "table",
        "pump",
    ):
        if field in fields:
            money = field in {"total", "subtotal", "discount", "vat", "cash", "change"}
            candidates.append((field, field, {}, *answer(field, money)))
    items = content["items"]
    names = [i["name_printed"] for i in items]
    for i, item in enumerate(items):
        if names.count(item["name_printed"]) != 1:
            continue
        if f"item:{i}:name" not in fields:  # the item must be identifiable on the paper
            continue
        fill = {"item": item["name_printed"], "unit": item["unit"]}
        if f"item:{i}:price" in fields:
            candidates.append(
                ("item_price", f"item:{i}:price", fill, *answer(f"item:{i}:price", True))
            )
        if item["qty"] != "1" and f"item:{i}:qty" in fields:
            candidates.append(("item_qty", f"item:{i}:qty", fill, *answer(f"item:{i}:qty")))
        if item["qty"] != "1" and f"item:{i}:amount" in fields:
            candidates.append(
                ("item_amount", f"item:{i}:amount", fill, *answer(f"item:{i}:amount", True))
            )
        prices = [x["price_printed"] for x in items]
        if (
            prices.count(item["price_printed"]) == 1
            and len(items) > 1
            and f"item:{i}:price" in fields
        ):
            candidates.append(
                (
                    "item_by_price",
                    f"item:{i}:name",
                    {"price": item["price_printed"]},
                    *answer(f"item:{i}:name"),
                )
            )
    if len(items) > 1 and "item:0:name" in fields:
        candidates.append(("first_item", "item:0:name", {}, *answer("item:0:name")))
    rng.shuffle(candidates)
    chosen, used = [], set()
    for kind, field, fill, answers, boxes in candidates:
        group = kind  # one question per template kind keeps types diverse within a receipt
        if group in used or field in {c[1] for c in chosen}:
            continue
        used.add(group)
        chosen.append((kind, field, fill, answers, boxes))
        if len(chosen) == config["questions_per_document"]:
            break
    absent = [k for k in UNANSWERABLE if k not in content["printed"] and k in QUESTIONS]
    if absent and chosen and rng.random() < config["unanswerable_probability"]:
        kind = rng.choice(absent)
        chosen[-1] = (kind, None, {}, [], [])
    out = []
    for kind, field, fill, answers, boxes in chosen:
        qtype, phrasings = QUESTIONS[kind]
        index = rng.randrange(len(phrasings))
        question = phrasings[index].format(ctx=ctx(kind, phrasings[index]), **fill)
        out.append(
            {
                "kind": kind,
                "template_id": f"{kind}:{index}",
                "question_type": qtype,
                "question": question,
                "answers": answers,
                "boxes": boxes,
            }
        )
    return out


# --- geometry and capture -----------------------------------------------------------------
def _solve(a, b):
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        for r in range(n):
            if r != c:
                f = m[r][c] / m[c][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c], strict=True)]
    return [m[i][n] / m[i][i] for i in range(n)]


def homography(src, dst):
    a, b = [], []
    for (x, y), (u, v) in zip(src, dst, strict=True):
        a.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        a.append([0, 0, 0, x, y, 1, -v * x, -v * y])
        b += [u, v]
    return _solve(a, b)  # 8 coefficients, h33 = 1


def apply_h(h, x, y):
    w = h[6] * x + h[7] * y + 1
    return (h[0] * x + h[1] * y + h[2]) / w, (h[3] * x + h[4] * y + h[5]) / w


def _curl(image, rng):
    w, h = image.size
    amp = rng.uniform(0, 0.025) * h
    phase = rng.uniform(0, math.pi)
    kind = rng.choice(["bow", "wave"])

    def dy(x):
        t = x / w
        return amp * (math.sin(math.pi * t) if kind == "bow" else math.sin(2 * math.pi * t + phase))

    pad = int(math.ceil(amp)) + 2
    out_h = h + 2 * pad
    mesh, steps = [], 32
    for k in range(steps):
        x0, x1 = int(k * w / steps), int((k + 1) * w / steps)
        quad = (
            x0,
            -pad - dy(x0),
            x0,
            out_h - pad - dy(x0),
            x1,
            out_h - pad - dy(x1),
            x1,
            -pad - dy(x1),
        )
        mesh.append(((x0, 0, x1, out_h), quad))
    rgba = image.convert("RGBA")
    warped = rgba.transform(
        (w, out_h), Image.Transform.MESH, mesh, Image.Resampling.BICUBIC, fillcolor=(0, 0, 0, 0)
    )

    def forward(x, y):
        return x, y + pad + dy(x)

    return warped, forward


def _noise_image(rng, size, sigma):
    """Seeded grain (Pillow's effect_noise uses an unseeded C generator)."""
    tile = Image.frombytes("L", (256, 256), rng.randbytes(256 * 256))
    tile = tile.point(lambda v: max(0, min(255, int(128 + (v - 128) * sigma / 74))))
    w, h = size
    grain = Image.new("L", size)
    for y in range(0, h, 256):
        for x in range(0, w, 256):
            grain.paste(tile.rotate(90 * rng.randrange(4)), (x, y))
    return grain.convert("RGB")


def _background(rng, size):
    w, h = size
    palette = [
        (122, 86, 56),
        (196, 196, 190),
        (64, 62, 66),
        (168, 186, 206),
        (222, 212, 192),
        (92, 110, 84),
    ]
    base = Image.new("RGB", size, rng.choice(palette))
    draw = ImageDraw.Draw(base)
    if rng.random() < 0.5:
        shade = tuple(max(0, c - rng.randrange(10, 30)) for c in base.getpixel((0, 0)))
        for y in range(0, h, rng.randrange(6, 18)):
            off = rng.uniform(0, 2 * math.pi)
            pts = [
                (x, y + 4 * math.sin(x / rng.uniform(40, 120) + off)) for x in range(0, w + 20, 20)
            ]
            draw.line(pts, fill=shade, width=rng.randrange(1, 4))
    noise = _noise_image(rng, size, rng.uniform(20, 50))
    return Image.blend(base, noise, 0.08).filter(ImageFilter.GaussianBlur(1.2))


def _light(image, rng, lo):
    w, h = image.size
    grad = Image.linear_gradient("L").rotate(rng.uniform(0, 360), expand=True).resize((w, h))
    grad = grad.point(lambda v: int(lo * 255 + (255 - lo * 255) * v / 255))
    return ImageChops.multiply(image, Image.merge("RGB", [grad] * 3))


def _shadow(image, rng):
    w, h = image.size
    mask = Image.new("L", (w, h), 255)
    draw = ImageDraw.Draw(mask)
    x, y = rng.uniform(-0.2, 0.8) * w, rng.uniform(-0.2, 0.8) * h
    draw.polygon(
        [
            (x, y),
            (x + rng.uniform(0.3, 0.9) * w, y + rng.uniform(-0.2, 0.2) * h),
            (x + rng.uniform(0.2, 0.9) * w, y + rng.uniform(0.3, 1.0) * h),
            (x - rng.uniform(0, 0.3) * w, y + rng.uniform(0.3, 0.9) * h),
        ],
        fill=int(rng.uniform(0.6, 0.85) * 255),
    )
    mask = mask.filter(ImageFilter.GaussianBlur(max(w, h) * 0.03))
    return ImageChops.multiply(image, Image.merge("RGB", [mask] * 3))


def _noise(image, rng, alpha):
    noise = _noise_image(rng, image.size, 60)
    return Image.blend(image, noise, alpha)


def _thermal_fade(image, rng):
    faded = ImageEnhance.Contrast(image).enhance(rng.uniform(0.55, 0.85))
    w, h = image.size
    band = Image.new("L", (w, h), 0)
    y = rng.uniform(0.1, 0.8) * h
    ImageDraw.Draw(band).rectangle(
        (0, y, w, y + rng.uniform(0.05, 0.2) * h), fill=int(rng.uniform(40, 90))
    )
    band = band.filter(ImageFilter.GaussianBlur(h * 0.02))
    return Image.composite(Image.new("RGB", (w, h), (250, 250, 248)), faded, band)


def capture(paper, rng, mode, config):
    """Returns final RGB image and a function mapping paper (x, y) to image pixels."""
    if rng.random() < 0.3 and mode != "clean":
        paper = _thermal_fade(paper, rng)
    pw, ph = paper.size
    if mode == "clean":
        pad = 24
        image = Image.new("RGB", (pw + 2 * pad, ph + 2 * pad), (255, 255, 255))
        image.paste(paper, (pad, pad))
        return image, lambda x, y: (x + pad, y + pad), rng.randrange(90, 96)
    if mode == "scan":
        pad = int(0.06 * max(pw, ph))
        canvas = (pw + 2 * pad, ph + 2 * pad)
        angle = math.radians(rng.uniform(-2.5, 2.5))
        cx, cy = canvas[0] / 2, canvas[1] / 2
        src = [(0, 0), (pw, 0), (pw, ph), (0, ph)]
        dst = []
        for x, y in src:
            dx, dy = x - pw / 2, y - ph / 2
            dst.append(
                (
                    cx + dx * math.cos(angle) - dy * math.sin(angle),
                    cy + dx * math.sin(angle) + dy * math.cos(angle),
                )
            )
        fwd, inv = homography(src, dst), homography(dst, src)
        bed = Image.new("RGB", canvas, tuple([rng.randrange(225, 245)] * 3))
        warped = paper.convert("RGBA").transform(
            canvas,
            Image.Transform.PERSPECTIVE,
            inv,
            Image.Resampling.BICUBIC,
            fillcolor=(0, 0, 0, 0),
        )
        bed.paste(warped, (0, 0), warped)
        image = bed.filter(ImageFilter.GaussianBlur(rng.uniform(0.2, 0.8)))
        image = ImageEnhance.Contrast(image).enhance(rng.uniform(0.9, 1.15))
        if rng.random() < 0.5:
            image = image.convert("L").convert("RGB")
        image = _noise(image, rng, rng.uniform(0.01, 0.04))
        return image, lambda x, y: apply_h(fwd, x, y), rng.randrange(72, 92)
    curled, curl = _curl(paper, rng)
    cw0, ch0 = curled.size
    canvas_h = int(ch0 * rng.uniform(1.15, 1.4))
    canvas_w = int(max(cw0 * rng.uniform(1.25, 1.6), canvas_h * 0.72))
    size = (canvas_w, canvas_h)
    cx, cy = (
        canvas_w / 2 + rng.uniform(-0.05, 0.05) * canvas_w,
        canvas_h / 2 + rng.uniform(-0.04, 0.04) * canvas_h,
    )
    angle = math.radians(rng.uniform(-6, 6))
    jitter = 0.05 * min(cw0, ch0)
    src = [(0, 0), (cw0, 0), (cw0, ch0), (0, ch0)]
    dst = []
    for x, y in src:
        dx, dy = x - cw0 / 2, y - ch0 / 2
        dst.append(
            (
                cx + dx * math.cos(angle) - dy * math.sin(angle) + rng.uniform(-jitter, jitter),
                cy + dx * math.sin(angle) + dy * math.cos(angle) + rng.uniform(-jitter, jitter),
            )
        )
    fwd, inv = homography(src, dst), homography(dst, src)
    scene = _background(rng, size)
    warped = curled.transform(
        size, Image.Transform.PERSPECTIVE, inv, Image.Resampling.BICUBIC, fillcolor=(0, 0, 0, 0)
    )
    scene.paste(warped, (0, 0), warped)
    if rng.random() < 0.6:
        scene = _shadow(scene, rng)
    scene = _light(scene, rng, rng.uniform(0.7, 0.95))
    tint = [rng.uniform(0.95, 1.05) for _ in range(3)]
    scene = Image.merge(
        "RGB",
        [
            ch.point(lambda v, t=t: min(255, int(v * t)))
            for ch, t in zip(scene.split(), tint, strict=True)
        ],
    )
    if rng.random() < 0.2:
        scene = scene.filter(ImageFilter.Kernel((5, 5), [0] * 10 + [1] * 5 + [0] * 10, 5))
    else:
        scene = scene.filter(ImageFilter.GaussianBlur(rng.uniform(0.0, 1.0)))
    scene = _noise(scene, rng, rng.uniform(0.02, 0.05))
    lo, hi = config["photo_long_side_px"]
    scale = rng.uniform(lo, hi) / max(size)
    final = scene.resize((int(canvas_w * scale), int(canvas_h * scale)), Image.Resampling.LANCZOS)

    def forward(x, y):
        u, v = apply_h(fwd, *curl(x, y))
        return u * scale, v * scale

    return final, forward, rng.randrange(62, 90)


def map_box(box, forward, size):
    x0, y0, x1, y1 = box
    pts = [forward(x0 + (x1 - x0) * t, y) for t in (0, 0.25, 0.5, 0.75, 1) for y in (y0, y1)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    raw = (min(xs), min(ys), max(xs), max(ys))
    w, h = size
    clipped = (max(0, raw[0]), max(0, raw[1]), min(w, raw[2]), min(h, raw[3]))
    area = max(1e-9, (raw[2] - raw[0]) * (raw[3] - raw[1]))
    kept = max(0, clipped[2] - clipped[0]) * max(0, clipped[3] - clipped[1])
    return clipped, 1 - kept / area


def legibility(gray, box):
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return 0, 0
    hist = gray.crop((x0, y0, x1, y1)).histogram()
    total, acc, p5, p95 = sum(hist), 0, None, None
    for value, count in enumerate(hist):
        acc += count
        if p5 is None and acc >= 0.05 * total:
            p5 = value
        if p95 is None and acc >= 0.95 * total:
            p95 = value
    return y1 - y0, p95 - p5


def _pick(rng, mix):
    r, acc = rng.random(), 0.0
    for key, weight in mix.items():
        acc += weight
        if r < acc:
            return key
    return key


def generate_document(index, fonts, config, seed):
    rng = random.Random(int(hashlib.sha256(f"{GENERATOR}:{seed}:{index}".encode()).hexdigest(), 16))
    paper_kind = _pick(rng, config["paper_mix"])
    a4 = paper_kind == "A4"
    category = config["a4_category"] if a4 else rng.choice(config["categories"])
    mode = _pick(rng, config["capture_mix"])
    content = make_content(rng, category, a4)
    paper, fields, template, family, overflow = build_receipt(content, fonts, rng, paper_kind)
    questions = make_questions(
        content, {k: v for k, v in fields.items() if k not in overflow}, rng, config
    )
    image, forward, quality = capture(paper, rng, mode, config)
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality, optimize=False)
    payload = buffer.getvalue()
    final, _ = canonical_image(payload)
    gray = final.convert("L")
    rules = config["legibility"]
    tasks, dropped = [], []
    for k, q in enumerate(questions):
        boxes, ok = [], True
        for box in q["boxes"]:
            mapped, clipped = map_box(box, forward, final.size)
            height, contrast = legibility(gray, mapped)
            if (
                clipped > rules["max_clipped_fraction"]
                or height < rules["min_box_height_px"]
                or contrast < rules["min_contrast"]
            ):
                ok = False
                dropped.append(
                    {
                        "question": k,
                        "height": height,
                        "contrast": contrast,
                        "clipped": round(clipped, 4),
                    }
                )
                break
            w, h = final.size
            boxes.append(
                {"x0": mapped[0] / w, "y0": mapped[1] / h, "x1": mapped[2] / w, "y1": mapped[3] / h}
            )
        if ok:
            tasks.append({**q, "index": k, "boxes": boxes})
    meta = {
        "index": index,
        "category": category,
        "paper": paper_kind,
        "capture": mode,
        "template": template,
        "font_family": family,
        "jpeg_quality": quality,
        "width": final.width,
        "height": final.height,
        "canonical_pixel_sha256": pixel_sha256(final),
        "legibility_dropped": dropped,
    }
    return payload, meta, tasks
