from PIL import Image, ImageDraw, ImageFont
img = Image.open('template.png').convert('RGBA')
d = ImageDraw.Draw(img)
font = ImageFont.load_default()
d.text((148, 377), 'TEST', font=font, fill=(255,0,0,255))
img.save('draw_test_output.png')
print('saved draw_test_output.png')
