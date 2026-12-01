# display.py
from PIL import Image
from waveshare_epd import epd7in5b_V2


def show(img):
    """Push RGB frame to e-paper."""
    img = img.convert("RGB")
    black = Image.new("1", img.size, 255)  #255 = white
    red = Image.new("1", img.size, 255)

    px = img.load()
    black_px = black.load()
    red_px = red.load()

    for y in range(img.height):
        for x in range(img.width):
            r, g, b = px[x, y]
            if r > 150 and g < 100 and b < 100:
                red_px[x, y] = 0  #red
            elif r + g + b < 384:
                black_px[x, y] = 0  #black

    epd = epd7in5b_V2.EPD()
    epd.init()
    epd.display(epd.getbuffer(black), epd.getbuffer(red))
    epd.sleep()


if __name__ == "__main__":
    show(Image.open("test.png"))