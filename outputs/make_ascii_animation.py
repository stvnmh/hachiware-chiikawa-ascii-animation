from pathlib import Path
import math
import webbrowser
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
# A larger terminal grid gives the face and silhouette room for real character cues.
W, H = 2400, 1440
COLS, ROWS = 300, 120
CELL_W, CELL_H = W // COLS, H // ROWS
DETAIL_SCALE = 1.5
def load_monospace_font():
    candidates = [
        r'C:\Windows\Fonts\consola.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
        '/System/Library/Fonts/Menlo.ttc',
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, 12)
        except OSError:
            continue
    return ImageFont.load_default()


FONT = load_monospace_font()
FRAMES, DURATION = 120, 50
BG = (2, 3, 8)
C = {
    'ink': (98, 69, 76), 'outline': (98, 88, 94), 'white': (255, 249, 231),
    'white2': (240, 231, 212), 'skin': (255, 245, 224), 'skin_shadow': (239, 223, 200), 'blue': (102, 182, 226), 'blue2': (151, 210, 241),
    'blue_dark': (64, 125, 177), 'pink': (250, 151, 180), 'pink_light': (255, 194, 207),
    'pink_dark': (217, 101, 139), 'yellow': (255, 221, 137), 'green': (120, 212, 158),
    'purple': (155, 123, 220), 'muted': (64, 75, 101),
    'ivory': (255, 250, 224), 'ivory2': (248, 231, 184), 'peach': (255, 181, 174),
    'redrose': (205, 69, 111), 'redrose2': (238, 111, 143), 'leaf': (92, 176, 119),
    'leaf2': (148, 209, 139), 'paper': (255, 164, 198), 'paper2': (240, 116, 169),
    'ribbon': (255, 252, 242), 'ribbon_shadow': (218, 225, 236),
}


def put_grid(d, x, y, ch, color, glow=False):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < COLS and 0 <= y < ROWS:
        px, py = x * CELL_W, y * CELL_H
        if glow:
            d.text((px, py), ch, font=FONT, fill=tuple(v // 3 for v in color))
        d.text((px, py), ch, font=FONT, fill=color)


def put(d, x, y, ch, color, glow=False):
    put_grid(d, x*DETAIL_SCALE, y*DETAIL_SCALE, ch, color, glow)


def ellipse(x, y, cx, cy, rx, ry):
    return ((x-cx)/rx)**2 + ((y-cy)/ry)**2 <= 1


def in_poly(x, y, pts):
    inside = False
    j = len(pts)-1
    for i, (xi, yi) in enumerate(pts):
        xj, yj = pts[j]
        if (yi > y) != (yj > y):
            cross = (xj-xi) * (y-yi) / ((yj-yi) or 1e-9) + xi
            if x < cross:
                inside = not inside
        j = i
    return inside


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x-a)/(b-a)))
    return t*t*(3-2*t)


def draw_character(d, cx, base, kind, mood='happy', blush=False, phase=0, arm=0):
    """Layer a recognizable character silhouette and carefully placed ASCII face."""
    hachi = kind == 'hachi'
    cx, base = cx*DETAIL_SCALE, base*DETAIL_SCALE
    cell=lambda x,y,ch,col,glow=False: put_grid(d,x,y,ch,col,glow)
    bob = round(0.30 * DETAIL_SCALE * math.sin(phase))
    cy = base - 21*DETAIL_SCALE + bob
    # Wide terminal-cell measurements compensate for the tall proportions of a text cell.
    head_rx, head_ry = (27*DETAIL_SCALE, 12.5*DETAIL_SCALE) if hachi else (27*DETAIL_SCALE, 13.0*DETAIL_SCALE)
    body_cy, body_rx, body_ry = base-8*DETAIL_SCALE, 20*DETAIL_SCALE, 9.2*DETAIL_SCALE
    ears = []
    if hachi:
        ears = [
            [(cx-20*DETAIL_SCALE,cy-7*DETAIL_SCALE),(cx-17*DETAIL_SCALE,cy-18*DETAIL_SCALE),(cx-14*DETAIL_SCALE,cy-20*DETAIL_SCALE),(cx-7*DETAIL_SCALE,cy-9*DETAIL_SCALE)],
            [(cx+7*DETAIL_SCALE,cy-9*DETAIL_SCALE),(cx+14*DETAIL_SCALE,cy-20*DETAIL_SCALE),(cx+17*DETAIL_SCALE,cy-18*DETAIL_SCALE),(cx+20*DETAIL_SCALE,cy-7*DETAIL_SCALE)],
        ]
    else:
        ears = [
            (cx-17*DETAIL_SCALE,cy-12*DETAIL_SCALE,3.5*DETAIL_SCALE,2.5*DETAIL_SCALE), (cx+17*DETAIL_SCALE,cy-12*DETAIL_SCALE,3.5*DETAIL_SCALE,2.5*DETAIL_SCALE)
        ]
    # Soft little arms and feet, with an outward Hachiware throwing arm.
    arm_shift = 2 if arm else 0
    left_arm = (cx-18*DETAIL_SCALE, base-9*DETAIL_SCALE, 6.2*DETAIL_SCALE, 3.2*DETAIL_SCALE)
    right_arm = (cx+18*DETAIL_SCALE+arm_shift*DETAIL_SCALE, base-9*DETAIL_SCALE-arm*2*DETAIL_SCALE, 6.2*DETAIL_SCALE, 3.2*DETAIL_SCALE)
    feet = [(cx-8*DETAIL_SCALE,base+0.8*DETAIL_SCALE,4.5*DETAIL_SCALE,3.4*DETAIL_SCALE),(cx+8*DETAIL_SCALE,base+0.8*DETAIL_SCALE,4.5*DETAIL_SCALE,3.4*DETAIL_SCALE)]

    def shape(x,y):
        body=ellipse(x,y,cx,body_cy,body_rx,body_ry)
        head=ellipse(x,y,cx,cy,head_rx,head_ry)
        ear=False
        if hachi:
            ear=any(in_poly(x,y,p) for p in ears)
        else:
            ear=any(ellipse(x,y,*e) for e in ears)
        armshape=ellipse(x,y,*left_arm) or ellipse(x,y,*right_arm)
        footshape=any(ellipse(x,y,*f) for f in feet)
        return body or head or ear or armshape or footshape, head, ear, body

    x0=max(0,int(cx-head_rx-6)); x1=min(COLS,int(cx+head_rx+7))
    y0=max(0,int(cy-22)); y1=min(ROWS,int(base+5))
    for gy in range(y0,y1):
        for gx in range(x0,x1):
            x,y=gx+0.5,gy+0.5
            inside,head,ear,body=shape(x,y)
            if not inside:
                continue
            # Hachiware's split blue cap follows a shallow central dip, plus blue ears.
            cap_edge=cy-4.0*DETAIL_SCALE-0.07*abs(x-cx)
            blue_part=hachi and (ear or (head and y<cap_edge))
            # A clean face field gives the eyes and cheeks the same strong contrast as the references.
            face_zone=head and abs(x-cx)<18*DETAIL_SCALE and cy-7.0*DETAIL_SCALE<y<cy+7.0*DETAIL_SCALE and not blue_part
            edge=False
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                if not shape(x+dx,y+dy)[0]:
                    edge=True; break
            if edge:
                if gy < cy-8: glyph='^'
                elif gy > base+1: glyph='v'
                elif gx < cx-21: glyph='('
                elif gx > cx+21: glyph=')'
                else: glyph='#'
                cell(gx,gy,glyph,C['outline'])
                continue
            if blue_part:
                ramp='@@%%##**'
                q=((gx*73856093)^(gy*19349663)^(gx*gy*83492791))%len(ramp)
                col=C['blue'] if q<4 else C['blue2']
                glyph=ramp[q]
            elif face_zone:
                glyph=('@','%','#','*')[((gx*17)^(gy*31)^(gx*gy))%4]
                col=C['skin'] if (gx+gy)%5 else C['skin_shadow']
            elif head:
                light=max(0,1-(((x-cx+7*DETAIL_SCALE)/(31*DETAIL_SCALE))**2+((y-cy+7*DETAIL_SCALE)/(16*DETAIL_SCALE))**2))
                ramp='@%#*'
                q=min(3,int((1-light)*3)+((gx+gy)%2))
                glyph=ramp[q]
                col=C['white'] if light>.2 else C['white2']
            else:
                glyph=('@','%','#','o')[((gx*13)^(gy*19)^(gx*gy*3))%4]
                col=C['white'] if hachi else C['white2']
            cell(gx,gy,glyph,col)

    # Trace Hachiware's graphic blue cap edge in a fine ASCII seam.
    if hachi:
        for gx in range(int(cx-head_rx+2),int(cx+head_rx-1)):
            x=gx+0.5
            yy=int(round(cy-4.0*DETAIL_SCALE-0.07*abs(x-cx)))
            if ellipse(x,yy+0.5,cx,cy,head_rx,head_ry):
                cell(gx,yy,'~',C['blue_dark'])

    ink=C['ink']
    # Distinct eyebrow shapes: soft arches on Chiikawa, worried inner lift on Hachiware.
    by=cy-(1.7 if hachi else 5)*DETAIL_SCALE
    if hachi:
        for dx,ch in [(-12,'/'),(-11,'-'),(-10,'-'),(8,'-'),(9,'-'),(10,'\\')]:
            cell(cx+dx*DETAIL_SCALE,by+ (DETAIL_SCALE if abs(dx)>10 else 0),ch,ink)
    else:
        for dx,ch in [(-12,'/'),(-11,'~'),(-10,'-'),(9,'-'),(10,'~'),(11,'\\')]:
            cell(cx+dx*DETAIL_SCALE,by,ch,ink)

    # Big rounded pupils with a two-cell highlight, modeled after each character's reference face.
    eye_y=cy+0.3*DETAIL_SCALE
    for ex in (cx-9*DETAIL_SCALE,cx+9*DETAIL_SCALE):
        for gy in range(int(eye_y-2.5*DETAIL_SCALE),int(eye_y+2.5*DETAIL_SCALE)):
            for gx in range(int(ex-3.5*DETAIL_SCALE),int(ex+3.6*DETAIL_SCALE)):
                if ellipse(gx+0.5,gy+0.5,ex,eye_y,2.7*DETAIL_SCALE,2.0*DETAIL_SCALE):
                    cell(gx,gy,'@' if (gx+gy)%3 else '#',ink)
        cell(ex-1*DETAIL_SCALE,eye_y-1.5*DETAIL_SCALE,'o',C['white'])
        cell(ex,eye_y-1*DETAIL_SCALE,'@',C['white'])

    # Pink oval cheeks with Chiikawa's characteristic hatch marks.
    cheek_y=cy+4.0*DETAIL_SCALE
    for side in (-1,1):
        qx=cx+side*17*DETAIL_SCALE
        for gy in range(int(cheek_y-2*DETAIL_SCALE),int(cheek_y+2*DETAIL_SCALE)):
            for gx in range(int(qx-5*DETAIL_SCALE),int(qx+6*DETAIL_SCALE)):
                if ellipse(gx+0.5,gy+0.5,qx,cheek_y,5.2*DETAIL_SCALE,2.0*DETAIL_SCALE):
                    cell(gx,gy,'@' if ((gx+gy)%3==0) else '*',C['pink'])
        if not hachi:
            for offset in (-2,0,2):
                cell(qx+offset*DETAIL_SCALE,cheek_y,'/',C['pink_dark'])
                cell(qx+(offset-1)*DETAIL_SCALE,cheek_y+1*DETAIL_SCALE,'/',C['pink_dark'])
        else:
            cell(qx-1*DETAIL_SCALE,cheek_y,'/',C['pink_dark'])
            cell(qx+1*DETAIL_SCALE,cheek_y,'/',C['pink_dark'])

    # Small nose and each signature mouth: Chiikawa's tiny w, Hachiware's open smile.
    if hachi:
        cell(cx,cy+3*DETAIL_SCALE,'v',ink)
        cell(cx-1*DETAIL_SCALE,cy+5*DETAIL_SCALE,'(',ink); cell(cx+1*DETAIL_SCALE,cy+5*DETAIL_SCALE,')',ink)
        cell(cx,cy+5*DETAIL_SCALE,'@',C['pink_dark']); cell(cx,cy+6*DETAIL_SCALE,'v',C['pink'])
    else:
        cell(cx,cy+3*DETAIL_SCALE,'.',ink)
        cell(cx-1*DETAIL_SCALE,cy+5*DETAIL_SCALE,'\\',ink)
        cell(cx,cy+5*DETAIL_SCALE,'w',ink); cell(cx+1*DETAIL_SCALE,cy+5*DETAIL_SCALE,'/',ink)

    # A tiny hand touches the bouquet during the carry and catch poses.
    if hachi and arm:
        cell(cx+24*DETAIL_SCALE,base-12*DETAIL_SCALE,'--o',C['white'])
    if not hachi and mood=='love':
        cell(cx-25*DETAIL_SCALE,base-12*DETAIL_SCALE,'o--',C['white'])


def draw_flower(d,cx,cy,rx,ry,petals,core,style='daisy'):
    """Paint a layered 2D blossom with ASCII glyphs, not a flower-shaped pixel sprite."""
    phase=(cx*7+cy*3)%9
    for dy in range(-ry,ry+1):
        for dx in range(-rx,rx+1):
            nx=dx/max(1,rx); ny=dy/max(1,ry)
            radius=math.sqrt(nx*nx+ny*ny)
            angle=math.atan2(ny,nx)
            scallop=0.88+0.12*math.cos(angle*9+phase)
            if radius>scallop:
                continue
            if radius<0.18:
                glyph='@' if (dx+dy)%2 else '#'
                color=core
            elif radius<0.32:
                glyph=('#','@','%','*')[(dx*3+dy*5)%4]
                color=petals[2] if len(petals)>2 else petals[-1]
            else:
                layer=min(len(petals)-1,int((radius-.28)*4.2))
                glyph=('@','%','#','*','+')[((dx*11+dy*7+int(angle*8))%5)]
                color=petals[layer]
                # Bright outer petal edges and darker folded creases add a layered look.
                if style=='rose' and radius>.66 and math.cos(angle*7+phase)>.72:
                    glyph='/' if dx*dy<0 else '\\'
                    color=petals[0]
                elif style=='daisy' and radius>.66:
                    glyph=('*','+','%')[abs(dx+dy)%3]
            put(d,cx+dx,cy+dy,glyph,color)
    put(d,cx,cy,'@',core,True)


def leaf(d,cx,cy,rx,ry,angle=0):
    """Filled tapered leaves shaded with green ASCII marks."""
    ca,sa=math.cos(angle),math.sin(angle)
    for dy in range(-ry,ry+1):
        for dx in range(-rx,rx+1):
            if ellipse(dx,dy,0,0,rx,ry):
                gx=round(cx+dx*ca-dy*sa); gy=round(cy+dx*sa+dy*ca)
                glyph=('<','%','@','>')[((dx*5+dy*3)**2)%4]
                put(d,gx,gy,glyph,C['leaf'] if (dx+dy)%3 else C['leaf2'])


def bouquet(d,x,y,trail=False):
    """A full hand-tied bouquet: layered flowers, filler sprigs and folded pink paper."""
    x,y=int(round(x)),int(round(y))
    # Folded wrapper wings sit behind the flowers and flare out at the top.
    left_wing=[(x-18,y+2),(x-13,y-8),(x-5,y-5),(x-8,y+9),(x-13,y+18),(x-18,y+12)]
    right_wing=[(x+18,y+2),(x+13,y-8),(x+5,y-5),(x+8,y+9),(x+13,y+18),(x+18,y+12)]
    for gy in range(y-8,y+19):
        for gx in range(x-19,x+20):
            if in_poly(gx+.5,gy+.5,left_wing) or in_poly(gx+.5,gy+.5,right_wing):
                glyph=('#','%','*','+')[((gx*7+gy*3)**2)%4]
                put(d,gx,gy,glyph,C['paper'] if (gx+gy)%4 else C['paper2'])
    # Gathered leafy stems rise from the tie and fan behind the flower heads.
    targets=[(-11,-2),(-5,-6),(1,-4),(8,-3),(13,0),(-2,1),(7,3)]
    for idx,(dx,dy) in enumerate(targets):
        for t in range(4,17):
            q=t/16
            sx=round(x+dx*(1-q))
            sy=y+17-round((17-dy)*q)
            put(d,sx,sy,'|' if (idx+t)%2 else '/',C['leaf'] if t%3 else C['leaf2'])
    # Broad leaves frame the bouquet and tuck between blooms.
    for spec in [(-14,5,5,2,-.45),(-12,0,4,2,.55),(-8,7,4,2,-.35),(13,5,5,2,.4),(15,0,4,2,-.5),(9,7,4,2,.4),(-3,5,3,2,.2),(5,4,3,2,-.3)]:
        leaf(d,x+spec[0],y+spec[1],spec[2],spec[3],spec[4])
    # Large focal flowers: ivory gerbera, layered pink carnations and rose-colored blooms.
    blooms=[
        (-11,-3,7,5,[C['ivory'],C['white'],C['ivory2']],(107,75,48),'daisy'),
        (-4,-7,7,5,[C['pink_dark'],C['pink'],C['pink_light']],C['redrose'],'carnation'),
        (4,-5,6,5,[C['ivory2'],C['ivory'],C['white']],(190,157,93),'daisy'),
        (11,-2,6,5,[C['redrose'],C['pink_dark'],C['redrose2']],(106,38,66),'rose'),
        (-1,1,7,5,[C['paper2'],C['pink'],C['peach']],C['pink_dark'],'carnation'),
        (7,3,5,4,[C['pink_dark'],C['redrose2'],C['pink']],(120,42,69),'rose'),
    ]
    for dx,dy,rx,ry,palette,core,style in blooms:
        draw_flower(d,x+dx,y+dy,rx,ry,palette,core,style)
    # Tiny white filler flowers and buds soften the edges, like clusters of baby's breath.
    for dx,dy in [(-17,-5),(-16,2),(-14,9),(-9,-9),(1,-10),(10,-8),(16,-5),(17,3),(13,9),(-7,8),(4,8)]:
        draw_flower(d,x+dx,y+dy,1,1,[C['white'],C['ivory'],C['white']],C['yellow'],'daisy')
    # Wide folded-paper cone, patterned all over, narrows to the ribboned handle.
    cone=[(x-14,y+7),(x+14,y+7),(x+9,y+25),(x+4,y+29),(x-4,y+29),(x-9,y+25)]
    for gy in range(y+7,y+30):
        for gx in range(x-15,x+16):
            if in_poly(gx+.5,gy+.5,cone):
                glyph=('#','%','*','+','@')[((gx*5+gy*9)**2)%5]
                put(d,gx,gy,glyph,C['paper'] if (gx+gy)%5 else C['pink_light'])
    # Darker ASCII seams define the folded edges, then a large ribbon ties the stems.
    for t in range(19):
        put(d,x-14+round(t*.28),y+7+t,'\\',C['pink_dark'])
        put(d,x+14-round(t*.28),y+7+t,'/',C['pink_dark'])
    # White satin band, two plush bow loops, a center knot, and two hanging tails.
    for dy in (16,17):
        for dx in range(-10,11):
            glyph='#' if (dx+dy)%3 else '%'
            put(d,x+dx,y+dy,glyph,C['ribbon'] if (dx+dy)%4 else C['ribbon_shadow'])
    # Fill the bow loops with bright ASCII marks so it reads as a bow, not a stripe.
    for side in (-1,1):
        loop_cx=x+side*6
        for ly in range(-4,5):
            for lx in range(-7,8):
                if ellipse(lx,ly,0,0,7,4) and lx*side<0:
                    glyph=('@','%','#','*','+')[((lx*5+ly*7)**2)%5]
                    shade=C['ribbon'] if (lx+ly)%4 else C['ribbon_shadow']
                    put(d,loop_cx+lx,y+16+ly,glyph,shade)
        # Gathered folds lead from the wide loop into the knot.
        for t in range(1,5):
            put(d,x+side*(6-t),y+16+round(t*.45),'/' if side<0 else '\\',C['ribbon_shadow'])
    # Tails taper down the pink wrap and finish in pointed ends.
    for t in range(3,14):
        put(d,x-2-round(t*.20),y+13+t,'#' if t%2 else '%',C['ribbon'])
        put(d,x+2+round(t*.20),y+13+t,'#' if t%2 else '%',C['ribbon'])
    put(d,x-3,y+26,'\\',C['ribbon_shadow'])
    put(d,x+3,y+26,'/',C['ribbon_shadow'])
    # Center knot sits over both loops.
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            put(d,x+dx,y+16+dy,'@' if dx==0 and dy==0 else '#',C['ribbon'] if (dx+dy)%2 else C['ribbon_shadow'])
    put(d,x-13,y+8,'\\\\',C['pink_light'])
    put(d,x+10,y+8,'////',C['pink_light'])
    if trail:
        for k in range(7):
            put(d,x-22-k*2,y+2+k%3,'.' if k%2 else '~',C['purple'] if k%2 else C['blue'])

def frame(i):
    im=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(im)
    p=i/FRAMES
    hachi_x,chi_x,base=43,156,61
    receive=smooth(.72,.84,p)*(1-smooth(.94,.99,p))
    wind=smooth(.08,.20,p)*(1-smooth(.29,.40,p))
    draw_character(d,hachi_x,base,'hachi','happy',False,p*math.tau+0.7, 1 if .08<p<.40 else 0)
    draw_character(d,chi_x,base,'chi','love' if receive>.3 else 'happy',receive>.35,p*math.tau,0)
    head_heart_y=base-40+round(.5*math.sin(p*math.tau))
    put(d,chi_x-1,head_heart_y,'<3',C['pink'],True)
    if p<.22:
        bouquet(d,hachi_x+47,31-int(3*wind),False)
    elif .20<=p<.82:
        t=smooth(.20,.82,p)
        bx=(hachi_x+47)+(chi_x-47-(hachi_x+47))*t
        by=30-5*math.sin(math.pi*t)
        bouquet(d,bx,by,True)
    elif p<.94:
        bouquet(d,chi_x-47,30,False)
    else:
        bouquet(d,hachi_x+47,31,False)
    # Hearts burst outward around Chiikawa as the bouquet reaches their paws.
    if .78 <= p < .96:
        burst=(p-.78)/.18
        origin_x,origin_y=chi_x-34,35
        for k in range(12):
            delay=(k%4)*.08
            flight=max(0.0,min(1.0,(burst-delay)/.72))
            if flight>0:
                radius=2+12*smooth(0,1,flight)
                angle=(math.tau*k/12)-math.pi/2
                hx=origin_x+math.cos(angle)*radius
                hy=origin_y+math.sin(angle)*radius*.72
                put(d,hx,hy,'<3',C['pink'] if k%2 else C['pink_light'],True)
    # A sparse orbit of terminal sparkles leaves the faces unobstructed.
    zones=[(13,35),(83,117),(181,190)]
    for k in range(18):
        ph=(p+k/18)%1
        lo,hi=zones[k%3]
        x=lo+(k*7)%(hi-lo+1)
        y=15+(k*11)%43-round(2*math.sin(math.tau*ph))
        if (k%3==0 and .45<ph<.96) or (k%3!=0 and .12<ph<.72):
            put(d,x,y,'<3' if k%5==0 else ('+' if k%2 else '*'),C['pink'] if k%5==0 else C['yellow'],True)
    for k in range(15):
        ph=(p+k/15)%1
        if ph<.48:
            x=20+(k*19)%160; y=16+(k*13)%45-round(2*math.sin(math.tau*ph))
            put(d,x,y,['.', '~', '+', '*'][k%4],C['pink'] if k%3==0 else C['yellow'])
    put(d,91,75,'i love you bubby <3',C['pink'],True)
    return im


def show_animation_popup(path):
    """Play the saved GIF in its own desktop window, scaled to fit the screen."""
    try:
        import tkinter as tk
        from PIL import ImageTk

        source=Image.open(path)
        frame_count=getattr(source,'n_frames',1)
        root=tk.Tk()
        root.title('Hachiware and Chiikawa')
        root.configure(bg='#020308')
        max_width=max(480,min(1200,root.winfo_screenwidth()-80))
        max_height=max(320,min(780,root.winfo_screenheight()-120))
        label=tk.Label(root,bg='#020308',bd=0)
        label.pack()
        root.resizable(False,False)

        def animate(index=0):
            source.seek(index)
            image=source.convert('RGB')
            image.thumbnail((max_width,max_height),Image.Resampling.LANCZOS)
            photo=ImageTk.PhotoImage(image)
            label.configure(image=photo)
            label.image=photo
            root.geometry(f'{image.width}x{image.height}')
            delay=max(20,int(source.info.get('duration',DURATION)))
            root.after(delay,animate,(index+1)%frame_count)

        animate(0)
        root.lift()
        root.focus_force()
        print('Animation popup opened. Close its window to return to VS Code.',flush=True)
        root.mainloop()
    except Exception as error:
        print(f'Could not open a desktop popup ({error}); opening the GIF in your browser instead.',flush=True)
        webbrowser.open(Path(path).resolve().as_uri(),new=2)


frames=[]
for i in range(FRAMES):
    frames.append(frame(i))
    if (i+1) % 10 == 0:
        print(f'Rendered {i+1}/{FRAMES} frames...', flush=True)

output = OUT/'hachiware_chiikawa_ascii.gif'
frames[0].save(output,save_all=True,append_images=frames[1:],duration=DURATION,loop=0,optimize=False,disposal=2)
print(f'Wrote {output} ({FRAMES} frames, {W}x{H})')
show_animation_popup(output)
