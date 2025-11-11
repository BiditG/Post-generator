from PIL import Image
import numpy as np
A = np.array(Image.open('template.png').convert('RGBA'))
B = np.array(Image.open('draw_test_output.png').convert('RGBA'))
print('shapes', A.shape, B.shape)
diff = (A.astype(int) - B.astype(int))
print('sum abs diff', abs(diff).sum())
# show nonzero count
print('nonzero pixels', (diff!=0).any(axis=2).sum())
