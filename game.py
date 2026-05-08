import pygame, sys, random
pygame.init()

# ── Screen & Grid ──────────────────────────────────────────────────────────────
SW, SH       = 980, 660
COLS, ROWS   = 12, 8
CS           = 46          # cell size
OX, OY       = 16, 72     # grid offset
PW           = 248        # panel width
PX           = SW - PW

NEUTRAL, PLAYER, AI = 0, 1, 2
MAX_ACTIONS   = 2
MISSILE_LAUNCHER_COST = 100
MISSILE_COST = 10
MISSILE_RADIUS = 8
MISSILE_SPLASH_RATIO = 0.6

# ── Palette ────────────────────────────────────────────────────────────────────
BG    = (12, 13, 22);   PBG  = (19, 21, 36);  BORD = (42, 50, 74)
TEXT  = (215, 218, 230); DIM  = (115, 120, 142); GOLD = (255, 208, 55)
PCOL  = (50,  138, 252); PLT  = (105, 178, 255)
ACOL  = (215,  52,  52); ALT  = (255, 105,  95)
GREEN = (72,  210, 130); RED  = (255,  75,  75)
FRTCL = (170, 178, 200)  # fortress color
FRMCL = (100, 195,  70)  # farm color
NPLAIN= (60,  75,  88);  NFOR = (38, 85, 54); NMTN = (92, 87, 82)
BONB  = (40,  98, 188);  BONH = (60, 132, 228); BONOF= (40, 42, 58)
BGRB  = (38,  110,  52); BGRH = (58, 150,  70)
BRMB  = (130,  85,  30); BRMH = (170, 115, 40)

# ── Fonts ──────────────────────────────────────────────────────────────────────
def F(s, bold=False):
    try:    return pygame.font.SysFont("segoeui", s, bold=bold)
    except: return pygame.font.SysFont(None, s+4, bold=bold)

fXL=F(30,True); fLG=F(19,True); fMD=F(15); fSM=F(13); fXS=F(11)

def ctr(surf, s, cx, cy):
    surf.blit(s,(cx-s.get_width()//2, cy-s.get_height()//2))

def wrap(txt, fnt, mw):
    words,lines,cur = txt.split(),[],""
    for w in words:
        t=(cur+" "+w).strip()
        if fnt.size(t)[0]<=mw: cur=t
        else:
            if cur: lines.append(cur)
            cur=w
    if cur: lines.append(cur)
    return lines

# ── Terrain ────────────────────────────────────────────────────────────────────
TERR = {
    'plains':  dict(prod=3, nc=NPLAIN, label='Plains'),
    'forest':  dict(prod=2, nc=NFOR,   label='Forest'),
    'mountain':dict(prod=1, nc=NMTN,   label='Mountain'),
}

# ── Floating text ──────────────────────────────────────────────────────────────
class Float:
    def __init__(self,txt,col,x,y): self.txt=txt;self.col=col;self.x=float(x);self.y=float(y);self.life=85
    def tick(self): self.y-=0.65; self.life-=1
    def draw(self,surf):
        s=fMD.render(self.txt,True,self.col); s.set_alpha(min(255,self.life*4))
        surf.blit(s,(int(self.x)-s.get_width()//2,int(self.y)))

class Missile:
    def __init__(self, x0, y0, x1, y1, on_complete):
        self.x0, self.y0 = x0, y0
        self.x1, self.y1 = x1, y1
        self.progress = 0.0
        self.on_complete = on_complete
        self.done = False

    def tick(self):
        if self.done: return
        self.progress += 0.045
        if self.progress >= 1:
            self.progress = 1
            self.on_complete()
            self.done = True

    def draw(self, surf):
        x = self.x0 + (self.x1 - self.x0) * self.progress
        y = self.y0 + (self.y1 - self.y0) * self.progress
        if not self.done:
            pygame.draw.line(surf, (255,180,80), (self.x0, self.y0), (x, y), 2)
            pygame.draw.circle(surf, (255,220,140), (int(x), int(y)), 6)
            pygame.draw.circle(surf, (255,120,30), (int(x), int(y)), 3)
        else:
            pygame.draw.circle(surf, (255,100,40), (int(x), int(y)), 12, 2)
            pygame.draw.circle(surf, (255,180,60), (int(x), int(y)), 6)

# ── Draw helpers ───────────────────────────────────────────────────────────────
def draw_crown(surf, x, y, size=11):
    pts = [
        (x,         y+size),
        (x,         y+size//2+1),
        (x+size//3, y+size*2//3),
        (x+size//2, y),
        (x+size*2//3, y+size*2//3),
        (x+size,    y+size//2+1),
        (x+size,    y+size),
    ]
    pygame.draw.polygon(surf, GOLD, pts)
    pygame.draw.polygon(surf, (200,160,20), pts, 1)
    for jx in [x+2, x+size//2-1, x+size-3]:
        pygame.draw.circle(surf, (255,80,80), (jx, y+size-3), 1)

def draw_fortress(surf, x, y, size=11, level=1):
    body = pygame.Rect(x, y+4, size, size-3)
    pygame.draw.rect(surf, FRTCL, body, border_radius=1)
    for bx in [x, x+4, x+8]:
        pygame.draw.rect(surf, FRTCL, (bx, y, 3, 5))
    pygame.draw.rect(surf, (30,30,50), (x+4, y+7, 3, 4))
    if level > 1:
        pygame.draw.rect(surf, (220,220,220), (x+size-4, y+1, 2, 2))
    if level > 2:
        pygame.draw.line(surf, (220,220,220), (x+2, y+3), (x+size-2, y+3), 1)

def draw_farm(surf, x, y, size=11):
    pygame.draw.line(surf, FRMCL, (x+size//2, y+size), (x+size//2, y+3), 2)
    for lx,ly,wr,hr in [(x+1,y+5,5,3),(x+size//2+1,y+5,4,3)]:
        pygame.draw.ellipse(surf, FRMCL, (lx,ly,wr,hr))
    pygame.draw.ellipse(surf, (180,220,80), (x+size//2-2,y,5,5))

# ── Tile ───────────────────────────────────────────────────────────────────────
class Tile:
    FARM_COST = 5
    MAX_FORTRESS_LEVEL = 2

    def __init__(self, col, row):
        self.col, self.row = col, row
        self.terrain   = random.choices(['plains','forest','mountain'], weights=[60,25,15])[0]
        self.base_prod = TERR[self.terrain]['prod']
        self.owner     = NEUTRAL
        self.troops    = random.randint(1,4)
        self.fortress  = 0
        self.farm      = False
        self.missile_launcher = False
        self.has_king  = False
        self.king_side = NEUTRAL
        self.px = OX + col*CS
        self.py = OY + row*CS
        self.rect = pygame.Rect(self.px, self.py, CS-2, CS-2)

    @property
    def prod(self):      return self.base_prod + (2 if self.farm else 0)
    @property
    def fort_cost(self): return self.base_prod * (3 + self.fortress)

    def owner_color(self):
        if self.owner==PLAYER: return PCOL
        if self.owner==AI:     return ACOL
        return TERR[self.terrain]['nc']

    def destroy_tile(self):
        king = self.has_king
        owner = self.owner
        self.owner = NEUTRAL
        self.troops = 0
        self.fortress = 0
        self.farm = False
        self.missile_launcher = False
        self.has_king = False
        self.king_side = NEUTRAL
        return king, owner

    def draw(self, surf, state='normal'):
        col = self.owner_color()
        if   state=='selected': ring,bw=(255,215,35),3
        elif state=='attack':   ring,bw=RED,2
        elif state=='move':     ring,bw=GREEN,2
        else:                   ring,bw=(0,0,0),1

        pygame.draw.rect(surf, col, self.rect, border_radius=4)
        pygame.draw.rect(surf, ring, self.rect, bw, border_radius=4)

        ix, iy = self.px+2, self.py+2
        if self.has_king:   draw_crown(surf,ix,iy,11);   ix+=13
        if self.fortress:   draw_fortress(surf,ix,iy,11,self.fortress); ix+=13
        if self.farm:       draw_farm(surf,ix,iy,11)
        if self.missile_launcher:
            pygame.draw.circle(surf, (180,120,180), (self.px+CS-9, self.py+9), 5)
            pygame.draw.circle(surf, (240,200,240), (self.px+CS-9, self.py+9), 2)

        sym={'forest':'*','mountain':'^','plains':''}[self.terrain]
        if sym:
            ts=fXS.render(sym,True,(190,190,190) if self.owner==NEUTRAL else (230,230,230))
            surf.blit(ts,(self.px+CS-ts.get_width()-4, self.py+2))

        tc=fSM.render(str(self.troops),True,(255,255,255))
        surf.blit(tc,(self.px+(CS-tc.get_width())//2-1, self.py+CS-tc.get_height()-4))

# ── Game ───────────────────────────────────────────────────────────────────────
class Game:
    def __init__(self): self.floats=[]; self.reset()

    def reset(self):
        self.grid  = [[Tile(c,r) for c in range(COLS)] for r in range(ROWS)]
        self.sel   = None
        self.turn  = PLAYER
        self.tnum  = 1
        self.msg   = "Select a blue territory. Protect your King!"
        self.mcol  = TEXT
        self.over  = False
        self.win   = None
        self.delay = 0
        self.floats= []
        self.log   = []
        self.actions = MAX_ACTIONS
        self.missile_source = None
        self.missiles = []

        pt = self.grid[ROWS//2][1]
        pt.owner=PLAYER; pt.troops=14; pt.has_king=True; pt.king_side=PLAYER

        at = self.grid[ROWS//2][COLS-2]
        at.owner=AI;     at.troops=14; at.has_king=True; at.king_side=AI

    # ── Topology ─────────────────────────────────────────────────────────────
    def nbs(self, col, row):
        for dc,dr in [(-1,0),(1,0),(0,-1),(0,1)]:
            nc,nr=col+dc,row+dr
            if 0<=nc<COLS and 0<=nr<ROWS: yield self.grid[nr][nc]

    # ── Combat ───────────────────────────────────────────────────────────────
    def attack(self, src, dst):
        if src.troops<=1: self.msg2("Need 2+ troops to attack!",ALT); return False
        atk=src.troops-1; src.troops=1; dfd=dst.troops

        while atk>0 and dfd>0:
            ar=random.randint(1,6)
            if dst.fortress:
                dr=max(random.randint(1,6) for _ in range(1+dst.fortress))
            else:
                dr=random.randint(1,6)
            if ar>dr: dfd-=1
            else:     atk-=1

        if atk>0:
            king_cap=dst.has_king
            dst.owner=src.owner; dst.troops=atk; dst.fortress=False
            if king_cap:
                self.float_t("KING CAPTURED!",GOLD,dst)
                self.msg2(f"Victory! King captured with {atk} troops!",GOLD)
                self.over=True; self.win=src.owner
            else:
                self.float_t(f"+{atk}",GREEN,dst)
                self.msg2(f"Victory! Captured with {atk} troops.",GREEN)
            self.addlog(f"T{self.tnum}: {'You' if src.owner==PLAYER else 'AI'} took ({dst.col},{dst.row}){'♛' if king_cap else ''}")
            if self.turn==PLAYER: self.spend_action()
            return True
        else:
            dst.troops=dfd
            self.msg2("Repelled!"+(" Fortress held!" if dst.fortress else ""),ALT)
            self.float_t("Repelled!",ALT,dst)
            if self.turn==PLAYER: self.spend_action()
            return False

    def move(self, src, dst):
        if src.troops<=1: self.msg2("Not enough troops!",ALT); return False
        m=src.troops-1; src.troops=1; dst.troops+=m
        self.msg2(f"Moved {m} troops."); self.float_t(f"+{m}",PLT,dst)
        if self.turn==PLAYER: self.spend_action()
        return True

    def build_fortress(self, t):
        if t.fortress >= Tile.MAX_FORTRESS_LEVEL:
            self.msg2("Fortress already at max level!"); return False
        c=t.fort_cost
        if t.troops<=c: self.msg2(f"Need {c+1}+ troops (fortress costs {c})."); return False
        t.troops-=c; t.fortress+=1
        if t.fortress==1:
            self.msg2(f"Fortress built! Defence doubled. ({c} troops spent)")
            self.float_t("Fortress!",FRTCL,t)
            self.addlog(f"T{self.tnum}: Fortress @ ({t.col},{t.row})")
        else:
            self.msg2(f"Fortress upgraded to level {t.fortress}! Defence increased. ({c} troops spent)")
            self.float_t(f"Fortress L{t.fortress}!",FRTCL,t)
            self.addlog(f"T{self.tnum}: Fortress L{t.fortress} @ ({t.col},{t.row})")
        if self.turn==PLAYER: self.spend_action()
        return True

    def build_farm(self, t):
        if t.farm: self.msg2("Already has a farm!"); return False
        c=Tile.FARM_COST
        if t.troops<=c: self.msg2(f"Need {c+1}+ troops (farm costs {c})."); return False
        t.troops-=c; t.farm=True
        self.msg2(f"Farm built! +2 production/turn. (5 troops spent)")
        self.float_t("Farm!",FRMCL,t)
        self.addlog(f"T{self.tnum}: Farm @ ({t.col},{t.row})")
        if self.turn==PLAYER: self.spend_action()
        return True

    def build_missile_launcher(self, t):
        if t.missile_launcher:
            self.msg2("Missile launcher already installed!"); return False
        if t.troops<=MISSILE_LAUNCHER_COST:
            self.msg2(f"Need {MISSILE_LAUNCHER_COST+1}+ troops (launcher costs {MISSILE_LAUNCHER_COST})."); return False
        t.troops-=MISSILE_LAUNCHER_COST; t.missile_launcher=True
        self.msg2("Missile launcher installed! Fire with [M].")
        self.float_t("Launcher!",(180,120,180),t)
        self.addlog(f"T{self.tnum}: Missile launcher @ ({t.col},{t.row})")
        if self.turn==PLAYER: self.spend_action()
        return True

    def start_missile(self, t):
        if not t.missile_launcher:
            self.msg2("No launcher on this territory."); return False
        if t.troops<=MISSILE_COST:
            self.msg2(f"Need {MISSILE_COST+1}+ troops to fire."); return False
        self.missile_source = t
        self.msg2("Select target tile for missile (radius 8).")
        return True

    def launch_missile(self, target):
        src = self.missile_source
        if not src or not src.missile_launcher:
            self.msg2("No missile ready."); return False
        dist = max(abs(target.col-src.col), abs(target.row-src.row))
        if dist>MISSILE_RADIUS:
            self.msg2("Target out of missile range."); return False
        src.troops -= MISSILE_COST
        if src.troops < 1: src.troops = 1

        def impact():
            king, owner = target.destroy_tile()
            self.float_t("MISSILE!",(255,100,50),target)
            if king:
                if owner==PLAYER:
                    self.msg2("Your King has been destroyed by missile!",ALT)
                    self.over=True; self.win=AI
                else:
                    self.msg2("Victory! Enemy King destroyed by missile!",GOLD)
                    self.over=True; self.win=PLAYER
                self.addlog(f"T{self.tnum}: Missile killed {'Your' if owner==PLAYER else 'Enemy'} King")
            else:
                self.msg2(f"Missile hit ({target.col},{target.row})!")
                self.addlog(f"T{self.tnum}: Missile hit ({target.col},{target.row})")

            for row in self.grid:
                for t in row:
                    if t is target: continue
                    if max(abs(t.col-target.col), abs(t.row-target.row))==1 and t.owner!=NEUTRAL:
                        owner_before = t.owner
                        damage = max(1, int(t.troops * MISSILE_SPLASH_RATIO))
                        t.troops = max(0, t.troops-damage)
                        if t.troops==0:
                            k, o = t.destroy_tile()
                            if k:
                                if o==PLAYER:
                                    self.msg2("Your King has been destroyed by missile splash!",ALT)
                                    self.over=True; self.win=AI
                                else:
                                    self.msg2("Victory! Enemy King lost to missile splash!",GOLD)
                                    self.over=True; self.win=PLAYER
                                self.addlog(f"T{self.tnum}: Missile splash killed {'Your' if o==PLAYER else 'Enemy'} King")
                        self.float_t(f"-{damage}",RED if owner_before==PLAYER else ALT,t)

        self.missile_source = None
        self.missiles.append(Missile(src.px+CS//2, src.py+CS//2, target.px+CS//2, target.py+CS//2, impact))
        return True

    # ── Turn ─────────────────────────────────────────────────────────────────
    def end_turn(self):
        for row in self.grid:
            for t in row:
                if t.owner!=NEUTRAL: t.troops+=t.prod
        if self.over: return
        self.turn=AI if self.turn==PLAYER else PLAYER
        self.tnum+=1; self.sel=None; self.missile_source=None
        if self.turn==PLAYER:
            self.actions = MAX_ACTIONS
            self.msg2("Your turn! Select a territory.")
        else:
            self.delay=52; self.msg2("Enemy is planning...",DIM)

    # ── AI ───────────────────────────────────────────────────────────────────
    def run_ai(self):
        my=[(t.col,t.row) for row in self.grid for t in row if t.owner==AI]

        # Protect AI king with fortress
        for row in self.grid:
            for t in row:
                if t.has_king and t.king_side==AI and t.fortress < Tile.MAX_FORTRESS_LEVEL and t.troops>t.fort_cost+2:
                    self._ai_fort(t)

        # Farms on safe interior
        for col,row in my:
            t=self.grid[row][col]
            if all(n.owner==AI for n in self.nbs(col,row)) and not t.farm and t.troops>Tile.FARM_COST+2 and random.random()<0.35:
                self._ai_farm(t)

        # Frontline fortresses
        for col,row in my:
            t=self.grid[row][col]
            if any(n.owner!=AI for n in self.nbs(col,row)) and t.fortress < Tile.MAX_FORTRESS_LEVEL and t.troops>t.fort_cost+3 and random.random()<0.30:
                self._ai_fort(t)

        # Targeted king snipe and stacking
        king = next((t for row in self.grid for t in row if t.owner==PLAYER and t.has_king), None)
        if king and self._ai_snipe_king(king):
            if self.over: return

        # Attack
        my.sort(key=lambda cr:-self.grid[cr[1]][cr[0]].troops)
        for col,row in my:
            src=self.grid[row][col]
            if src.troops<=1: continue
            tgts=[n for n in self.nbs(col,row) if n.owner!=AI]
            if not tgts: continue
            ktgts=[n for n in tgts if n.has_king and n.king_side==PLAYER]
            if ktgts and src.troops-1>=ktgts[0].troops*(2 if ktgts[0].fortress else 1):
                self.attack(src,ktgts[0])
                if self.over: return; continue
            tgts.sort(key=lambda e:(e.owner!=PLAYER, e.troops*(2 if e.fortress else 1)))
            if src.troops-1>tgts[0].troops*(2 if tgts[0].fortress else 1)-1:
                self.attack(src,tgts[0])
                if self.over: return

        # Reinforce
        for row in self.grid:
            for t in row:
                if t.owner!=AI or t.troops<=2: continue
                ns=list(self.nbs(t.col,t.row))
                if not any(n.owner!=AI for n in ns):
                    for n in ns:
                        if n.owner==AI and any(x.owner!=AI for x in self.nbs(n.col,n.row)):
                            n.troops+=t.troops-1; t.troops=1; break

        if not self.over: self.end_turn()

    def _ai_fort(self,t):
        if t.fortress < Tile.MAX_FORTRESS_LEVEL and t.troops>t.fort_cost+1:
            t.troops-=t.fort_cost; t.fortress+=1
    def _ai_farm(self,t):
        if not t.farm and t.troops>Tile.FARM_COST+1: t.troops-=Tile.FARM_COST; t.farm=True

    def _ai_snipe_king(self, king):
        nearby = [n for n in self.nbs(king.col,king.row) if n.owner==AI and n.troops>1]
        if nearby:
            best = max(nearby, key=lambda t:t.troops)
            required = king.troops * (1 + king.fortress)
            if best.troops-1 >= required and random.random() < 0.8:
                self.addlog(f"T{self.tnum}: AI launches king snipe from ({best.col},{best.row})")
                return self.attack(best, king)

        candidates = [n for n in self.nbs(king.col,king.row) if n.owner==AI]
        if not candidates:
            return False
        target = max(candidates, key=lambda t:t.troops)
        support = [t for r in self.grid for t in r if t.owner==AI and t is not target and t.troops>1 and abs(t.col-target.col)+abs(t.row-target.row)==1 and not any(x.owner!=AI for x in self.nbs(t.col,t.row))]
        if support and target.troops < king.troops*2 and random.random() < 0.65:
            sup = max(support, key=lambda t:t.troops)
            self.addlog(f"T{self.tnum}: AI stacks forces at ({target.col},{target.row})")
            return self.move(sup, target)
        return False

    # ── Input ─────────────────────────────────────────────────────────────────
    def click_grid(self, pos):
        if self.over or self.turn!=PLAYER or self.delay>0: return
        for row in self.grid:
            for t in row:
                if t.rect.collidepoint(pos):
                    if self.missile_source:
                        self.launch_missile(t)
                        return
                    self._pick(t); return

    def _pick(self, t):
        sel=self.sel
        if sel is None:
            if t.owner==PLAYER:
                self.sel=t
                ne=sum(1 for n in self.nbs(t.col,t.row) if n.owner!=PLAYER)
                self.msg2(f"({t.col},{t.row}): {t.troops} troops | {t.prod}/turn"
                         +(" KING" if t.has_king else "")
                         +(" FORT" if t.fortress else "")
                         +(" FARM" if t.farm else "")
                         +f" | {ne} targets adj")
            else: self.msg2("Pick one of your blue territories.")
            return
        if self.missile_source:
            if t is self.missile_source:
                self.msg2("Cannot target source tile with missile."); return
            self.launch_missile(t)
            return
        if t is sel: self.sel=None; self.msg2("Deselected."); return
        nb=list(self.nbs(sel.col,sel.row))
        if t in nb:
            if t.owner==PLAYER: self.move(sel,t)
            else:               self.attack(sel,t)
            self.sel=None
        elif t.owner==PLAYER:
            self.sel=t
            self.msg2(f"({t.col},{t.row}): {t.troops} troops."+(" KING" if t.has_king else ""))
        else:
            self.msg2("Must act on an adjacent territory!")

    def key(self, k):
        if k==pygame.K_r: self.reset(); return
        if self.over or self.turn!=PLAYER or self.delay>0: return
        if k in (pygame.K_e,pygame.K_RETURN): self.end_turn()
        elif k==pygame.K_f and self.sel: self.build_fortress(self.sel); self.sel=None
        elif k==pygame.K_b and self.sel: self.build_farm(self.sel); self.sel=None
        elif k==pygame.K_l and self.sel: self.build_missile_launcher(self.sel); self.sel=None
        elif k==pygame.K_m and self.sel: self.start_missile(self.sel)
        elif k==pygame.K_ESCAPE: self.sel=None; self.missile_source=None; self.msg2("Deselected.")

    # ── Helpers ───────────────────────────────────────────────────────────────
    def msg2(self,t,c=TEXT): self.msg=t; self.mcol=c
    def float_t(self,t,c,tile): self.floats.append(Float(t,c,tile.px+CS//2,tile.py))
    def spend_action(self):
        if self.turn!=PLAYER: return True
        self.actions -= 1
        if self.actions>0: return True
        self.msg2("No actions left. Enemy turn...",ALT)
        self.end_turn()
        return False
    def addlog(self,t):
        self.log.append(t)
        if len(self.log)>5: self.log.pop(0)
    def count(self,o):    return sum(1 for r in self.grid for t in r if t.owner==o)
    def troopsum(self,o): return sum(t.troops for r in self.grid for t in r if t.owner==o)

    # ── Update ────────────────────────────────────────────────────────────────
    def update(self):
        if self.delay>0:
            self.delay-=1
            if self.delay==0: self.run_ai()
        for m in self.missiles: m.tick()
        self.missiles=[m for m in self.missiles if not m.done]
        for f in self.floats: f.tick()
        self.floats=[f for f in self.floats if f.life>0]

    # ── Draw ──────────────────────────────────────────────────────────────────
    def draw(self):
        screen.fill(BG)
        self._header()
        self._grid_draw()
        for m in self.missiles: m.draw(screen)
        btns=self._panel()
        for f in self.floats: f.draw(screen)
        if self.over: self._overlay()
        return btns

    def _header(self):
        pygame.draw.rect(screen,PBG,(0,0,PX,OY-4))
        pygame.draw.line(screen,BORD,(0,OY-4),(PX,OY-4))
        h=fXS.render("Click=select  |  Adj.enemy=attack  |  Adj.ally=reinforce  |  [F]=Fortress  [B]=Farm  [M]=Missile  [E]=End Turn  [R]=Restart",True,DIM)
        screen.blit(h,(16,10))
        who="YOUR TURN" if self.turn==PLAYER else "AI THINKING..."
        col=PLT if self.turn==PLAYER else ALT
        badge=fLG.render(who,True,col)
        screen.blit(badge,(PX-badge.get_width()-14,8))
        screen.blit(fXS.render(f"Turn {self.tnum}",True,DIM),(PX-60,29))

    def _grid_draw(self):
        atk,mov=set(),set()
        if self.sel:
            for n in self.nbs(self.sel.col,self.sel.row):
                if n.owner!=PLAYER: atk.add((n.col,n.row))
                else:               mov.add((n.col,n.row))
        for row in self.grid:
            for t in row:
                k=(t.col,t.row)
                if self.sel is t:  st='selected'
                elif k in atk:     st='attack'
                elif k in mov:     st='move'
                else:              st='normal'
                t.draw(screen,st)

    def _panel(self):
        pygame.draw.rect(screen,PBG,(PX,0,PW,SH))
        pygame.draw.line(screen,BORD,(PX,0),(PX,SH),2)
        x,y=PX+12,10

        s=fXL.render("EMPIRE",True,GOLD); screen.blit(s,(x,y)); y+=s.get_height()+2
        screen.blit(fXS.render("Territory Conquest",True,DIM),(x,y)); y+=14
        self.hl(y,x); y+=9

        tot=COLS*ROWS; pc=self.count(PLAYER); ac=self.count(AI)
        pt=self.troopsum(PLAYER); at=self.troopsum(AI)

        self.sec("TERRITORIES",x,y); y+=16
        for lbl,val,col in [("You:",f"{pc} ({100*pc//tot}%)",PLT),("Enemy:",f"{ac} ({100*ac//tot}%)",ALT)]:
            screen.blit(fSM.render(lbl,True,DIM),(x,y)); screen.blit(fSM.render(val,True,col),(x+55,y)); y+=15
        bw=PW-24
        pygame.draw.rect(screen,DIM,(x,y,bw,7),border_radius=3)
        if pc: pygame.draw.rect(screen,PCOL,(x,y,int(bw*pc/tot),7),border_radius=3)
        if ac: pygame.draw.rect(screen,ACOL,(x+bw-int(bw*ac/tot),y,int(bw*ac/tot),7),border_radius=3)
        y+=13

        self.sec("TROOPS",x,y); y+=16
        for lbl,val,col in [("You:",str(pt),PLT),("Enemy:",str(at),ALT)]:
            screen.blit(fSM.render(lbl,True,DIM),(x,y)); screen.blit(fSM.render(val,True,col),(x+55,y)); y+=15
        if self.turn==PLAYER:
            screen.blit(fSM.render(f"Actions left: {self.actions}",True,TEXT),(x,y)); y+=15
        y+=2; self.hl(y,x); y+=8

        # Selected tile + build buttons
        self.sec("SELECTED TERRITORY",x,y); y+=15
        btn_fort=btn_farm=btn_mis=None
        sel=self.sel
        if sel and sel.owner==PLAYER:
            screen.blit(fSM.render(f"({sel.col},{sel.row})  {TERR[sel.terrain]['label']}",True,TEXT),(x,y)); y+=14
            screen.blit(fSM.render(f"Troops: {sel.troops}   Prod: {sel.prod}/turn",True,TEXT),(x,y)); y+=14
            if sel.has_king:   screen.blit(fXS.render("King is here — defend at all cost!",True,GOLD),(x,y));   y+=12
            if sel.fortress:   screen.blit(fXS.render(f"Fortress lvl {sel.fortress} ({1+sel.fortress}x defence)",True,FRTCL),(x,y)); y+=12
            if sel.farm:       screen.blit(fXS.render("Farm active (+2 prod/turn)",True,FRMCL),(x,y));   y+=12
            y+=2

            fc=sel.fort_cost; can_f=sel.fortress < Tile.MAX_FORTRESS_LEVEL and sel.troops>fc
            btn_fort=self._bbtn(x,y,f"[F]  Fortress  (-{fc} troops)",can_f,BGRB,BGRH); y+=23

            can_b=not sel.farm and sel.troops>Tile.FARM_COST
            btn_farm=self._bbtn(x,y,f"[B]  Farm  (-5 troops)",can_b,BRMB,BRMH); y+=23

            can_m=not sel.missile_launcher and sel.troops>MISSILE_LAUNCHER_COST
            btn_mis=self._bbtn(x,y,f"[L]  Launcher  (-{MISSILE_LAUNCHER_COST} troops)",can_m,(120,60,180),(160,90,220)); y+=23
        else:
            screen.blit(fXS.render("No territory selected.",True,DIM),(x,y)); y+=12
            y+=46

        y+=3; self.hl(y,x); y+=8

        self.sec("STATUS",x,y); y+=13
        for line in wrap(self.msg,fXS,PW-24):
            screen.blit(fXS.render(line,True,self.mcol),(x,y)); y+=13
        y+=3; self.hl(y,x); y+=8

        self.sec("COMBAT LOG",x,y); y+=12
        for e in self.log[-5:]:
            screen.blit(fXS.render(e,True,DIM),(x,y)); y+=12
        y+=3; self.hl(y,x); y+=8

        self.sec("LEGEND",x,y); y+=12
        for key,d in TERR.items():
            pygame.draw.rect(screen,d['nc'],(x,y,9,9),border_radius=2)
            screen.blit(fXS.render(f"{d['label']}  +{d['prod']}/turn",True,DIM),(x+13,y)); y+=12
        y+=2
        draw_fortress(screen,x,y,9)
        screen.blit(fXS.render("  Fortress — stronger defence",True,FRTCL),(x+12,y)); y+=12
        draw_farm(screen,x,y,9)
        screen.blit(fXS.render("  Farm — +2 prod/turn",True,FRMCL),(x+12,y)); y+=12
        pygame.draw.rect(screen,(180,120,180),(x,y,9,9),border_radius=2)
        screen.blit(fXS.render("  Missile launcher — fire [M]",True,(180,120,180)),(x+12,y)); y+=12
        draw_crown(screen,x,y,9)
        screen.blit(fXS.render("  King — capture = instant win!",True,GOLD),(x+12,y)); y+=12

        btn_e=pygame.Rect(PX+8,SH-50,PW-16,42)
        can=self.turn==PLAYER and not self.over and self.delay==0
        mx,my=pygame.mouse.get_pos()
        bc=BONH if btn_e.collidepoint(mx,my) and can else (BONB if can else BONOF)
        pygame.draw.rect(screen,bc,btn_e,border_radius=8)
        pygame.draw.rect(screen,BORD,btn_e,1,border_radius=8)
        bl=fLG.render("END TURN  [E]",True,TEXT if can else DIM)
        ctr(screen,bl,btn_e.centerx,btn_e.centery)
        return btn_e,btn_fort,btn_farm,btn_mis

    def _bbtn(self,x,y,label,can,col,hov):
        r=pygame.Rect(x,y,PW-24,20)
        mx,my=pygame.mouse.get_pos()
        bc=hov if r.collidepoint(mx,my) and can else (col if can else BONOF)
        pygame.draw.rect(screen,bc,r,border_radius=4)
        s=fXS.render(label,True,TEXT if can else DIM)
        screen.blit(s,(r.x+5,r.y+(r.h-s.get_height())//2))
        return r if can else None

    def hl(self,y,x=None):
        x=x if x else PX+12
        pygame.draw.line(screen,BORD,(x,y),(SW-10,y))

    def sec(self,t,x,y):
        screen.blit(fXS.render(t,True,(125,130,155)),(x,y))

    def _overlay(self):
        ov=pygame.Surface((SW,SH),pygame.SRCALPHA); ov.fill((0,0,0,172)); screen.blit(ov,(0,0))
        if self.win==PLAYER: msg,sub,col="VICTORY!","You captured the enemy King!",PLT
        else:                msg,sub,col="DEFEATED!","Your King has been captured.",ALT
        cx=SW//2
        ctr(screen,fXL.render(msg,True,col),cx,SH//2-52)
        ctr(screen,fMD.render(sub,True,TEXT),cx,SH//2-18)
        ctr(screen,fSM.render("Press  R  to play again",True,DIM),cx,SH//2+18)

# ── Main ───────────────────────────────────────────────────────────────────────
screen=pygame.display.set_mode((SW,SH))
pygame.display.set_caption("EMPIRE  ·  Territory Conquest")
clock=pygame.time.Clock()

def main():
    game=Game()
    while True:
        game.update()
        btns=game.draw()
        pygame.display.flip()
        clock.tick(60)
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: pygame.quit(); sys.exit()
            if ev.type==pygame.KEYDOWN: game.key(ev.key)
            if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                btn_e,btn_f,btn_b,btn_l=btns
                if btn_e and btn_e.collidepoint(ev.pos):
                    if game.turn==PLAYER and not game.over and game.delay==0: game.end_turn()
                elif btn_f and btn_f.collidepoint(ev.pos):
                    if game.sel: game.build_fortress(game.sel); game.sel=None
                elif btn_b and btn_b.collidepoint(ev.pos):
                    if game.sel: game.build_farm(game.sel); game.sel=None
                elif btn_l and btn_l.collidepoint(ev.pos):
                    if game.sel: game.build_missile_launcher(game.sel); game.sel=None
                else:
                    game.click_grid(ev.pos)

if __name__=="__main__":
    main()