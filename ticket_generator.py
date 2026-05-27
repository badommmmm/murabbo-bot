import qrcode
from PIL import Image, ImageDraw, ImageFont
import io


def generate_ticket_image(ticket_code: str, full_name: str, category_name: str, ticket_num: int = 1) -> io.BytesIO:
    """Генерирует красивый QR-билет как изображение"""

    # Размеры билета
    W, H = 800, 480
    img = Image.new("RGB", (W, H), color="#0D0D0D")
    draw = ImageDraw.Draw(img)

    # Фон — градиент-полосы для эффекта
    for i in range(H):
        alpha = int(20 * (1 - i / H))
        draw.line([(0, i), (W, i)], fill=(alpha, alpha, alpha + 15))

    # Декоративная линия слева
    draw.rectangle([0, 0, 6, H], fill="#E63946")

    # Заголовок
    try:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 28)
        font_med = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        font_code = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 13)
    except:
        font_big = font_med = font_small = font_code = ImageFont.load_default()

    # Название концерта
    draw.text((30, 30), "MURABBO", font=font_big, fill="#E63946")
    draw.text((30, 68), "TRIBUTE TO BMTH", font=font_med, fill="#FFFFFF")

    # Разделитель
    draw.line([(30, 105), (460, 105)], fill="#333333", width=1)

    # Инфо
    draw.text((30, 120), "📅  18 июля 2025  •  19:00", font=font_small, fill="#AAAAAA")
    draw.text((30, 148), "📍  VM Бар, Садыка Азимова 59", font=font_small, fill="#AAAAAA")

    # Разделитель
    draw.line([(30, 180), (460, 180)], fill="#333333", width=1)

    # Имя и категория
    draw.text((30, 195), full_name.upper(), font=font_med, fill="#FFFFFF")
    draw.text((30, 228), category_name, font=font_small, fill="#E63946")

    # Номер билета
    draw.text((30, 270), f"БИЛЕТ", font=font_small, fill="#666666")
    draw.text((30, 292), f"#{ticket_num:04d}", font=font_big, fill="#FFFFFF")

    # Код билета
    draw.text((30, 355), "КОД БИЛЕТА:", font=font_small, fill="#666666")
    draw.text((30, 378), ticket_code, font=font_code, fill="#AAAAAA")

    # Пунктирная линия разрыва
    for y_dot in range(20, H - 20, 8):
        draw.ellipse([(490, y_dot), (494, y_dot + 4)], fill="#222222")

    # QR код
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=6,
        border=2,
    )
    qr.add_data(ticket_code)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#FFFFFF", back_color="#0D0D0D")
    qr_img = qr_img.resize((240, 240))

    # Вставить QR
    img.paste(qr_img, (520, 120))

    # Надпись под QR
    draw.text((540, 370), "Предъявите при входе", font=font_small, fill="#666666")

    # Нижняя полоса
    draw.rectangle([0, H - 40, W, H], fill="#1A1A1A")
    draw.text((30, H - 28), "⚡ MURABBO x BMTH TRIBUTE • 2025", font=font_small, fill="#444444")

    buf = io.BytesIO()
    img.save(buf, format="PNG", quality=95)
    buf.seek(0)
    return buf
