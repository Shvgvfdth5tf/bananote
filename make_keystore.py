"""ساخت کلید امضای برنامه (بدون نیاز به Java) — فقط یه بار اجرا کن:
    pip install cryptography
    python make_keystore.py
فایل bananote.p12 کنار همین فایل ساخته می‌شه. اون رو و رمزش رو جای امن نگه دار."""
import datetime
import getpass
import os
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

ALIAS = "bananote"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bananote.p12")

if os.path.exists(OUT):
    sys.exit(f"⚠️ فایل {OUT} از قبل هست. پاکش نکن! اگه واقعاً می‌خوای کلید جدید بسازی، اول اون رو جای دیگه ببر.")

pw = getpass.getpass("یه رمز برای کلید بنویس (حداقل ۸ حرف، موقع تایپ چیزی نشون نمی‌ده): ")
if len(pw) < 8:
    sys.exit("رمز باید حداقل ۸ حرف باشه.")
if getpass.getpass("رمز رو دوباره بنویس: ") != pw:
    sys.exit("دو رمز یکی نبود. دوباره اجرا کن.")

key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
name = x509.Name([
    x509.NameAttribute(NameOID.COMMON_NAME, "Raz"),
    x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Bananote"),
    x509.NameAttribute(NameOID.COUNTRY_NAME, "IR"),
])
now = datetime.datetime.now(datetime.timezone.utc)
cert = (x509.CertificateBuilder()
        .subject_name(name).issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=10000))
        .sign(key, hashes.SHA256()))

enc = (serialization.PrivateFormat.PKCS12.encryption_builder()
       .kdf_rounds(50000)
       .key_cert_algorithm(pkcs12.PBES.PBESv1SHA1And3KeyTripleDESCBC)
       .hmac_hash(hashes.SHA1())
       .build(pw.encode()))
data = pkcs12.serialize_key_and_certificates(ALIAS.encode(), key, cert, None, enc)
with open(OUT, "wb") as f:
    f.write(data)
print(f"✓ ساخته شد: {OUT}")
print(f"  alias (اسم کلید): {ALIAS}")
