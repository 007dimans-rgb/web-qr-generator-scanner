"""
Модуль генерації QR-кодів
"""
import qrcode
from PIL import Image
import io
import base64


class QRGenerator:
    """Генератор QR-кодів різних типів"""
    
    @staticmethod
    def generate_text_qr(text, size=300, color='black'):
        """
        Генерація QR-коду з тексту
        
        Args:
            text (str): Текст для кодування
            size (int): Розмір зображення в пікселях
            color (str): Колір QR-коду (HEX або назва кольору)
        
        Returns:
            str: QR-код у форматі base64
        """
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(text)
        qr.make(fit=True)
        
        # Створення зображення
        img = qr.make_image(fill_color=color, back_color="white")
        img = img.resize((size, size), Image.Resampling.LANCZOS)
        
        # Конвертація в base64
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        img_str = base64.b64encode(buffer.getvalue()).decode()
        
        return f'data:image/png;base64,{img_str}'
    
    @staticmethod
    def generate_url_qr(url, size=300):
        """Генерація QR-коду для URL"""
        return QRGenerator.generate_text_qr(url, size)
    
    @staticmethod
    def generate_wifi_qr(ssid, password, encryption='WPA', size=300):
        """
        Генерація QR-коду для Wi-Fi мережі
        
        Args:
            ssid (str): Назва мережі
            password (str): Пароль
            encryption (str): Тип шифрування (WPA, WEP, nopass)
            size (int): Розмір зображення
        """
        wifi_string = f'WIFI:S:{ssid};T:{encryption};P:{password};;'
        return QRGenerator.generate_text_qr(wifi_string, size)
    
    @staticmethod
    def generate_contact_qr(name, phone, email, size=300):
        """
        Генерація QR-коду для контакту (vCard)
        
        Args:
            name (str): Ім'я контакту
            phone (str): Номер телефону
            email (str): Email адреса
            size (int): Розмір зображення
        """
        vcard = f'''BEGIN:VCARD
VERSION:3.0
FN:{name}
TEL:{phone}
EMAIL:{email}
END:VCARD'''
        return QRGenerator.generate_text_qr(vcard, size)