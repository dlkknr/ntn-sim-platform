import math


def baytlara_cevir(sayilar: list[int], e: int, n: int) -> bytes:
    """Her sayının s^e mod n değerini alıp tek baytlık (0-255) diziye çevirir."""
    return bytes(pow(s, e, n) & 0xFF for s in sayilar)


def metne_cevir(veri: bytes) -> str:
    """Baytları önce UTF-8, olmazsa Latin-1 (Türkçe/geniş bayt kaybı olmadan) olarak okur."""
    try:
        return veri.decode("utf-8")
    except UnicodeDecodeError:
        return veri.decode("latin-1", errors="replace")


# 1. Arkadaşının verdiği değerleri buraya gir (satırın tamamını eksiksiz yaz):
n = 48319
e = 17
sifreli_metin = "12445 38262 2475 23941 19388 37372 45265 2585 44586 45049 23941 44586 2475"

sayilar = [int(x) for x in sifreli_metin.split()]

# 1. Senaryo: Private Key (d) ile imzalandı/şifrelendi -> Public Key (e) ile çöz
ham_e = [pow(s, e, n) for s in sayilar]
bayt_e = bytes(x & 0xFF for x in ham_e)
print("Public Key (e) ham sayılar:", ham_e)
print("Public Key (e) bayt karşılığı:", bayt_e)
print("Public Key (e) ile metin:", metne_cevir(bayt_e))
print("-" * 50)

# 2. Senaryo: Public Key (e) ile şifrelendi -> n'yi çarpanlara ayırıp d bul
p = q = None
for i in range(2, math.isqrt(n) + 1):
    if n % i == 0:
        
        q = n // i
        break

if p and q:
    phi = (p - 1) * (q - 1)
    d = pow(e, -1, phi)

    ham_d = [pow(s, d, n) for s in sayilar]
    bayt_d = bytes(x & 0xFF for x in ham_d)

    print(f"Bulunan p={p}, q={q}, phi={phi}, d={d}")
    print("Private Key (d) ham sayılar:", ham_d)
    print("Private Key (d) bayt karşılığı:", bayt_d)
    print("Private Key (d) ile metin:", metne_cevir(bayt_d))
else:
    print("n büyük olduğu için otomatik çarpanlara ayrılamadı.")