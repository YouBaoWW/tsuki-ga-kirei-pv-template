# -*- coding: utf-8 -*-
# 把 角色.json 里的设定和 pictures.py 里的构图拼成每张图的完整提示词。
import re
from pictures import PIC, EDIT, ALL, COVER

HEAD = '''Call your built-in image generation tool exactly once to make ONE picture from the brief below, using the attached images as references. Pass the brief to the tool as written. Do not run shell commands, do not read files, do not write code, do not search, do not edit the picture afterwards. When the picture is done, answer with the single word done.

BRIEF
'''
WORDS = {'女': dict(she='she', her='her', hers='hers', him='her', girl='girl'), '男': dict(she='he', her='his', hers='his', him='him', girl='boy')}

def person(text, sex):
    w = WORDS.get(sex, WORDS['女']); text = text.replace('[him]self', 'himself' if sex == '男' else 'herself')
    s = re.sub(r'\[(she|her|hers|him|girl)\]', lambda m: w[m.group(1)], text)
    return re.sub(r'(^|[.!] |\n)([a-z])', lambda m: m.group(1) + m.group(2).upper(), s)      # sentences start with a capital

def who(c):
    rows = [('Hair', c.get('头发')), ('Eyes', c.get('眼睛')), ('On and around the head', c.get('头部')), ('Outfit', c.get('衣服')), ('Also', c.get('补充'))]
    s = 'Who [she] is: ' + ' '.join(f'{a}: {b.strip().rstrip("。.")}.' for a, b in rows if b and b.strip())
    if c.get('不要画', '').strip(): s += f'\nDo NOT draw: {c["不要画"].strip().rstrip("。.")}.'
    return s

STAND = '''Image 2 is a plain grey stand-in figure without any design. Take from it the canvas, the crop, the camera, the place, size and tilt of the head, the pose of the body, the arms and every single finger, the direction of the eyes and the facial expression. Take nothing else from it: not the plain grey hair, not the grey eyes, not the plain off-white dress and not the grey belt.'''

def brief(c, k, n_ref=1, pose=STAND):
    """c: 角色设定; k: 图号; n_ref: 设定图有几张（第 1 张之后的都是补充参考）; 返回提示词正文"""
    sex = c.get('性别', '女')
    more = '' if n_ref < 2 else (' Image 3 shows more details of the same [girl].' if n_ref == 2 else f' Images 3 to {n_ref+1} show more details of the same [girl].')
    if k in EDIT:
        base, *_, text = EDIT[k]
        s = f'''Use case: precise edit of an existing illustration for an animated music video.
Image 1 is the picture to edit. Image 2 is the character sheet of the same [girl], only for reference. Image 3 is a plain grey stand-in figure; it only shows the kind of expression that is wanted, take nothing else from it.
Change ONLY [her] facial expression (eyes, brows, mouth, blush) and keep everything else of image 1 exactly as it is, in the same place and at the same size, so that the two pictures can be cut one after the other without any jump: canvas 1536x1024, head tilt, head position, outline of the face, hair, fringe, everything on the head, clothes, line art, colours, and the flat pure green #00FF00 background. [her] eyes keep their colour, place and size.
New expression: {text}
No hands, no text, no border, nothing added. Everything outside the face is pixel-identical to image 1.
'''
        return person(s, sex)
    text = PIC[k][4]; alone = k in ('HAND_V', 'N08')
    s = f'''Use case: identity-preserve, a new pose of one character for an animated music video.
Image 1 is the character sheet of the [girl] to draw. It is the single source of truth for [her] face, hair, eyes, outfit, accessories and colours.{more} Copy every design detail, including which side things are on. Do not mirror [him].
{pose}
Drawing style: the style of image 1, crisp thin line art, soft cel shading, fine highlights. Do not restyle, simplify or posterize it.
{who(c)}
Pose and composition: {text}
Only the edges that crop image 2 may crop [him]. If [her] hair or clothes are shorter or longer than in image 2, let them follow [her] own design with the same movement. Anything that stands above the head must fit into the picture completely where there is room in image 2.
'''
    s += '' if k == 'CH_E1' else 'Background: one flat pure chroma-key green #00FF00, no shadow, gradient or floor. Nothing on [him] may have this green. No cast light, green or magenta tint on [him].\n'
    s += '''Tasteful and non-sexualized; the clothes stay closed and in their normal position. No text, letters, logos, watermark, panels, borders or extra characters.
'''
    s += ('Production QA, these take precedence: (1) the hand is anatomically coherent with exactly five digits and is the correct hand; (2) sleeve and skin match image 1; (3) nothing of the stand-in figure except the pose is left.\n' if alone else
          'Production QA, these take precedence: (1) every visible hand is anatomically coherent with exactly five digits, left and right hand are not confused, every arm is connected to its own shoulder in a natural way; (2) every accessory matches image 1 and sits on the correct side; (3) [her] face reads as the same [girl] as image 1; (4) nothing of the stand-in figure except the pose is left.\n')
    return person(s + 'One standalone full-bleed illustration of one character.\n', sex)

def cover(c, n_ref=1, pose=None):
    """the painted picture for the cover: with its background, no green screen"""
    more = '' if n_ref < 2 else ' Image 3 shows more details of the same [girl].'; pose = pose or STAND.replace('the canvas, the crop,', 'the canvas, the place, the light, the crop,')
    s = f'''Use case: identity-preserve, key illustration for the cover of an animated music video.
Image 1 is the character sheet of the [girl] to draw. It is the single source of truth for [her] face, hair, eyes, outfit, accessories and colours.{more} Copy every design detail, including which side things are on. Do not mirror [him].
{pose}
Drawing style: the style of image 1 with crisp thin line art, but with a cover-quality finish: beautifully painted light, rich detail in the eyes, the hair strands and the cloth. Do not restyle, simplify, flatten or posterize it.
{who(c)}
{COVER[4]}
Never full body: only the bottom edge may crop [her] body; long hair may leave the picture at the right and at the bottom. Everything on [her] head is complete inside the picture.
Tasteful and non-sexualized; the clothes stay closed and in their normal position. No text, letters, logos, watermark, signature, panels, borders, extra characters or animals.
Production QA, these take precedence: (1) every visible hand is anatomically coherent with exactly five digits, left and right hand are not confused, every arm is connected to its own shoulder in a natural way; (2) every accessory matches image 1 and sits on the correct side; (3) [her] face reads as the same [girl] as image 1; (4) the moon is a clean round sphere, not cut by [her] hair in odd ways; (5) nothing of the figure in image 2 except the layout is left.
One standalone full-bleed illustration of one character.
'''
    return person(s, c.get('性别', '女'))

def refs(k, sheets, standin, drawn):
    """这张图要附上的参考图，按顺序"""
    return [drawn(EDIT[k][0]), sheets[0], standin(k)] if k in EDIT else [sheets[0], standin(k)] + sheets[1:]
