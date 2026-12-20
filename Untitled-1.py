import math

n = ...      # Arkadaşının n değeri
e = ...      # Arkadaşının e değeri
sifreli_metin = "..."

# 1. n sayısını çarpanlarına ayırıp p ve q'yu bul (küçük n değerleri için)
p = q = None
for i in range(2, math.isqrt(n) + 1):
    if n % i == 0:
        p = i
        q = n // i
        break

sayilar = [int(x) for x in sifreli_metin.split()]

if p and q:
    phi = (p - 1) * (q - 1)
    d = pow(e, -1, phi)
    print(f"Bulunan p={p}, q={q}, d={d}")
    print("d ile çözülünce:", "".join(chr(pow(s, d, n)) for s in sayilar))
else:
    print("n çok büyük, çarpanlara ayrılamadı.")

# Sayısal değerleri de gör (harf değil, sayı veya birleşik kod mu anlamak için)
print("Çözülen sayısal değerler (e ile):", [pow(s, e, n) for s in sayilar])