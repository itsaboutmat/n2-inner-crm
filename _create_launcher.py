"""
Gera robot.ico + Dashboard N2.lnk na raiz do projeto.
Execute com: backend\.venv\Scripts\python.exe _create_launcher.py
"""
import struct, os, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))

# ── Paleta de cores (tema indigo da aplicação) ────────────────────────────────
TRANSPARENT  = (0,   0,   0,   0)
INDIGO       = (79,  70, 229, 255)
LIGHT_INDIGO = (129,120, 255, 255)
DARK_INDIGO  = (55,  48, 163, 255)
CYAN         = (6,  182, 212, 255)
WHITE        = (255,255, 255, 255)
DARK_BG      = (30,  41,  59, 255)
SLATE        = (100,116, 139, 255)

# ── Desenho do robô em 32x32 (lista de (r,g,b,a) row-major top-left) ─────────
def make_robot_32():
    W = 32
    px = [TRANSPARENT] * (W * W)

    def s(x, y, c):
        if 0 <= x < W and 0 <= y < W:
            px[y * W + x] = c

    def r(x1, y1, x2, y2, c):
        for yy in range(y1, y2 + 1):
            for xx in range(x1, x2 + 1):
                s(xx, yy, c)

    # Antena
    r(15, 2, 16, 3, CYAN)
    r(15, 4, 16, 5, SLATE)

    # Cabeça (borda + preenchimento)
    r(9,  6, 22, 15, DARK_INDIGO)
    r(10, 7, 21, 14, INDIGO)
    r(10, 7, 21,  8, LIGHT_INDIGO)   # destaque superior

    # Olho esquerdo
    r(11, 9, 13, 12, WHITE)
    r(12,10, 12, 11, CYAN)
    # Olho direito
    r(19, 9, 21, 12, WHITE)
    r(20,10, 20, 11, CYAN)

    # Boca
    r(13,13, 19, 14, DARK_INDIGO)
    for xx in range(13, 20, 2):
        s(xx, 13, CYAN)

    # Pescoço
    r(14,16, 17, 17, DARK_INDIGO)

    # Corpo
    r(6, 18, 25, 27, DARK_INDIGO)
    r(7, 19, 24, 26, INDIGO)

    # Painel do peito
    r(10,20, 21, 25, DARK_BG)
    for xx in [12, 15, 18]:          # luzes ciano
        r(xx-1, 21, xx, 22, CYAN)
    r(11, 24, 20, 24, CYAN)          # barra inferior

    # Braço esquerdo
    r(3, 19,  5, 26, DARK_INDIGO)
    r(4, 20,  4, 25, INDIGO)
    # Braço direito
    r(26,19, 28, 26, DARK_INDIGO)
    r(27,20, 27, 25, INDIGO)

    # Perna esquerda
    r(9, 28, 14, 31, DARK_INDIGO)
    r(10,28, 13, 31, INDIGO)
    # Perna direita
    r(17,28, 22, 31, DARK_INDIGO)
    r(18,28, 21, 31, INDIGO)

    return px


def scale_half(px32):
    """Reduz 32x32 → 16x16 por média de bloco 2x2."""
    out = []
    for ty in range(16):
        for tx in range(16):
            rs = gs = bs = as_ = 0
            for dy in range(2):
                for dx in range(2):
                    r, g, b, a = px32[(ty*2+dy)*32 + (tx*2+dx)]
                    rs += r; gs += g; bs += b; as_ += a
            out.append((rs//4, gs//4, bs//4, as_//4))
    return out


def make_bmp_chunk(pixels, size):
    """Serializa pixels como BMP DIB (32 bpp BGRA, bottom-up) para embutir no ICO."""
    data = bytearray()
    # BITMAPINFOHEADER (40 bytes), height dobrado = pixels + máscara AND
    data.extend(struct.pack('<IiiHHIIiiII',
        40, size, size * 2, 1, 32, 0, 0, 0, 0, 0, 0))
    # Pixels em ordem bottom-up, formato BGRA
    for y in range(size - 1, -1, -1):
        for x in range(size):
            r, g, b, a = pixels[y * size + x]
            data.extend([b, g, r, a])
    # Máscara AND (todos zeros = tudo visível)
    row_bytes = ((size + 31) // 32) * 4
    data.extend(bytes(row_bytes * size))
    return bytes(data)


def create_ico(path):
    px32 = make_robot_32()
    px16 = scale_half(px32)

    entries = [
        (32, make_bmp_chunk(px32, 32)),
        (16, make_bmp_chunk(px16, 16)),
    ]

    n = len(entries)
    header = struct.pack('<HHH', 0, 1, n)   # reserved=0, type=1(ICO), count
    offset = 6 + n * 16                      # após header + diretório

    directory = b''
    for size, bmp in entries:
        directory += struct.pack('<BBBBHHII',
            size, size, 0, 0, 1, 32, len(bmp), offset)
        offset += len(bmp)

    with open(path, 'wb') as f:
        f.write(header)
        f.write(directory)
        for _, bmp in entries:
            f.write(bmp)

    print(f"  robot.ico  ({os.path.getsize(path):,} bytes)")


def create_shortcut(lnk_path, target, icon_path):
    ps = (
        f'$s=New-Object -ComObject WScript.Shell;'
        f'$l=$s.CreateShortcut("{lnk_path}");'
        f'$l.TargetPath="{target}";'
        f'$l.IconLocation="{icon_path},0";'
        f'$l.Description="Dashboard N2 - N2 Inner CRM";'
        f'$l.WindowStyle=1;'
        f'$l.Save()'
    )
    subprocess.run(
        ['powershell', '-NoProfile', '-Command', ps],
        check=True, capture_output=True
    )
    print(f"  Dashboard N2.lnk criado")


if __name__ == '__main__':
    ico_path = os.path.join(ROOT, 'robot.ico')
    lnk_path = os.path.join(ROOT, 'Dashboard N2.lnk')
    bat_path  = os.path.join(ROOT, 'N2 Inner CRM.bat')

    print("Criando ícone do robô...")
    create_ico(ico_path)

    print("Criando atalho 'Dashboard N2'...")
    create_shortcut(lnk_path, bat_path, ico_path)

    print("\nPronto! Dê dois cliques em 'Dashboard N2.lnk' para abrir o sistema.")
