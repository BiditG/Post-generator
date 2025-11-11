from PIL import Image, ImageChops

def diff_region(img1_path, img2_path, box):
    a = Image.open(img1_path).convert('RGBA')
    b = Image.open(img2_path).convert('RGBA')
    ra = a.crop(box)
    rb = b.crop(box)
    diff = ImageChops.difference(ra, rb)
    # count non-zero pixels in diff
    bbox = diff.getbbox()
    if not bbox:
        return 0
    # compute ratio of non-zero pixels
    nonzero = 0
    px = diff.getdata()
    for p in px:
        if p[0] or p[1] or p[2] or p[3]:
            nonzero += 1
    return nonzero / (diff.size[0]*diff.size[1])

template = 'template.png'
generated = 'posts_debug_one/post_train_000001.png'
boxes = [(148,377,148+781,377+200),(148,587,148+781,587+200),(148,797,148+781,797+200),(148,1007,148+781,1007+200)]
for i,box in enumerate(boxes):
    ratio = diff_region(template, generated, box)
    print(f'option {i} diff ratio: {ratio:.4f}')
    
# whole-image diff
from PIL import ImageChops
a = Image.open(template).convert('RGBA')
b = Image.open(generated).convert('RGBA')
d = ImageChops.difference(a, b)
print('whole image diff bbox:', d.getbbox())
print('done')
