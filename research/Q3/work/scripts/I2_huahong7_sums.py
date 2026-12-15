rows = {9:1,10:3,13:28,23:4,25:14,33:11,35:5, 5:14,14:6,45:31,47:15,44:3, 6:52,11:9,12:19,29:4,46:26,37:9, 2:3,7:5,24:6,26:8,27:7,34:1, 28:3, 15:22,16:5,39:17, 20:28, 19:17, 36:21}
etch_dry = sum(rows[k] for k in (9,10,13,23,25,33,35))
print("dry plasma etch rows 9,10,13,23,25,33,35:", etch_dry)
print("  conductor-type (poly 28, metal 14, DRIE 11, deep trench 3, bevel 1):", 28+14+11+3+1)
print("  dielectric-type (VIGUS 4, via 5):", 4+5)
print("CVD/PECVD (11,12,29,46):", 9+19+4+26, " furnace dep (6):", 52, " EPI (37):", 9)
print("PVD (2,7,24,26,27,34):", 3+5+6+8+7+1, " Cu ECP (28):", 3)
print("implant (15,16,39):", 22+5+17, " CMP:", 28, " scanner:", 17, " track:", 21)
