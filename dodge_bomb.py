# 重複したコードの修正
import math
import os
import random
import sys
import time
import pygame as pg


WIDTH, HEIGHT = 1100, 650

# 【練習問題1】押下キーと移動量の対応関係を表す辞書DELTAの定義
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


# 【練習問題3】画面内or画面外の判定を行う関数
def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内か画面外かを判定し、真理値タプルを返す
    引数 obj_rct: こうかとんRect または 爆弾Rect
    戻り値: 横方向・縦方向の判定結果タプル（True: 画面内 / False: 画面外）
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:
        tate = False
    return yoko, tate


# 【追加機能1】ゲームオーバー画面（ブラックアウト・泣きこうかとん・文字表示）の関数
def gameover(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面（ブラックアウト、泣きこうかとん、Game Over文字）を5秒間表示する
    引数 screen: 画面Surface
    戻り値: なし
    """
    bo_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(bo_img, (0, 0, 0), (0, 0, WIDTH, HEIGHT))
    bo_img.set_alpha(200)

    fonto = pg.font.Font(None, 80)
    txt = fonto.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    bo_img.blit(txt, txt_rct)

    cry_img = pg.transform.rotozoom(pg.image.load("fig/8.png"), 0, 0.9)
    cry_rct1 = cry_img.get_rect(center=(WIDTH // 2 - 200, HEIGHT // 2))
    cry_rct2 = cry_img.get_rect(center=(WIDTH // 2 + 200, HEIGHT // 2))
    bo_img.blit(cry_img, cry_rct1)
    bo_img.blit(cry_img, cry_rct2)

    screen.blit(bo_img, (0, 0))
    pg.display.update()
    time.sleep(5)


# 【追加機能2】時間経過で爆弾が拡大・加速するためのリスト生成関数
def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    サイズの異なる爆弾Surfaceのリストと加速度のリストを生成して返す
    引数: なし
    戻り値: (爆弾Surfaceのリスト, 加速度のリスト) のタプル
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs


# 【追加機能3】飛ぶ方向に従ってこうかとん画像を切り替えるための辞書生成関数
def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量タプルに対応する画像Surfaceの辞書を返す
    引数: なし
    戻り値: キーが移動量タプル、値がrotozoomしたSurfaceの辞書
    """
    kk_img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    kk_img1 = pg.transform.flip(kk_img0, True, False)
    return {
        (0, 0): kk_img0,
        (-5, 0): kk_img0,
        (-5, -5): pg.transform.rotozoom(kk_img0, -45, 1.0),
        (0, -5): pg.transform.rotozoom(kk_img1, 90, 1.0),
        (+5, -5): pg.transform.rotozoom(kk_img1, 45, 1.0),
        (+5, 0): kk_img1,
        (+5, +5): pg.transform.rotozoom(kk_img1, -45, 1.0),
        (0, +5): pg.transform.rotozoom(kk_img1, -90, 1.0),
        (-5, +5): pg.transform.rotozoom(kk_img0, 45, 1.0),
    }


# 【追加機能4】追従型爆弾の移動方向ベクトルを計算する関数
def calc_orientation(
    org: pg.Rect, dst: pg.Rect, current_xy: tuple[float, float]
) -> tuple[float, float]:
    """
    orgから見てdstがある方向への正規化された方向ベクトルを返す
    距離が300未満の場合は慣性としてcurrent_xyをそのまま返す
    引数 org: 爆弾Rect
    引数 dst: こうかとんRect
    引数 current_xy: 現在の速度ベクトルタプル
    戻り値: 移動すべき方向ベクトルタプル (vx, vy)
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    norm = math.sqrt(dx**2 + dy**2)
    if norm < 300:
        return current_xy
    vx = dx / norm * math.sqrt(50)
    vy = dy / norm * math.sqrt(50)
    return vx, vy


# 【追加機能5（独自）】時間経過に応じてこうかとんの移動速度を加速させる関数
def calc_kk_move(sum_mv: list[int], tmr: int) -> list[float]:
    """
    経過時間に応じてこうかとんの移動量を加速させて返す
    引数 sum_mv: 基本移動量リスト [dx, dy]
    引数 tmr: 経過フレーム数
    戻り値: 加速後の移動量リスト [acc_dx, acc_dy]
    """
    acc = 1.0 + min(tmr // 250, 15) * 0.5
    return [sum_mv[0] * acc, sum_mv[1] * acc]


# 【追加機能6（独自）】新しい爆弾をこうかとんから離れた位置に生成する関数
def create_bomb(bb_img: pg.Surface, kk_rct: pg.Rect) -> list[pg.Rect | float]:  # Issue指摘箇所を修正（戻り値の型ヒントを具体化）
    """
    こうかとんから離れたランダムな位置に新しい爆弾のデータを生成して返す
    引数 bb_img: 初期の爆弾Surface
    引数 kk_rct: こうかとんRect（出現位置が重ならないようにするため）
    戻り値: [爆弾Rect, vx, vy] のリスト
    """
    bb_rct = bb_img.get_rect()
    while True:
        bb_rct.center = random.randint(0, WIDTH), random.randint(0, HEIGHT)
        dx = kk_rct.centerx - bb_rct.centerx
        dy = kk_rct.centery - bb_rct.centery
        if math.sqrt(dx**2 + dy**2) >= 300:
            break
    vx = random.choice([-5.0, +5.0])
    vy = random.choice([-5.0, +5.0])
    return [bb_rct, vx, vy]


# 【追加機能7（独自）】シールドアイテムのSurfaceとRectを生成する関数
def create_shield_item() -> tuple[pg.Surface, pg.Rect]:
    """
    シールドアイテム用のSurfaceとランダム座標のRectを生成して返す
    引数: なし
    戻り値: (アイテムSurface, アイテムRect) のタプル
    """
    item_img = pg.Surface((30, 30))
    pg.draw.circle(item_img, (0, 200, 255), (15, 15), 15)
    pg.draw.circle(item_img, (255, 255, 255), (15, 15), 10, 2)
    item_img.set_colorkey((0, 0, 0))
    item_rct = item_img.get_rect()
    item_rct.center = random.randint(50, WIDTH - 50), random.randint(50, HEIGHT - 50)
    return item_img, item_rct


def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")

    # 【追加機能3】方向別こうかとん画像辞書の取得
    kk_imgs = get_kk_imgs()
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200

    # 【練習問題2・追加機能2・追加機能6】拡大爆弾リストの準備と初期爆弾の生成
    bb_imgs, bb_accs = init_bb_imgs()
    bombs = [create_bomb(bb_imgs[0], kk_rct)]

    # 【追加機能7（独自）】シールドアイテムと残り無敵フレーム数の初期化
    item_img, item_rct = None, None
    shield_tmr = 0

    clock = pg.time.Clock()
    tmr = 0
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
        screen.blit(bg_img, [0, 0])

        # 【追加機能6（独自）】250フレームごとに爆弾を1個追加（最大6個まで）
        if tmr > 0 and tmr % 250 == 0 and len(bombs) < 6:
            bombs.append(create_bomb(bb_imgs[0], kk_rct))

        # 【追加機能7（独自）】5秒（250フレーム）ごとにアイテム未出現なら配置する
        if tmr > 0 and tmr % 250 == 0 and item_img is None:
            item_img, item_rct = create_shield_item()

        # 【練習問題1】押下キーに応じた基本移動量の計算
        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, tpl in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += tpl[0]
                sum_mv[1] += tpl[1]

        # 【追加機能5（独自）】こうかとんの移動速度を時間経過で加速
        acc_mv = calc_kk_move(sum_mv, tmr)
        kk_rct.move_ip(acc_mv)

        # 【練習問題3】こうかとんが画面外に出たら元の位置に戻す
        if check_bound(kk_rct) != (True, True):
            kk_rct.move_ip(-acc_mv[0], -acc_mv[1])

        # 【追加機能3】飛ぶ方向に応じたこうかとん画像の切り替え
        kk_img = kk_imgs[tuple(sum_mv)]
        screen.blit(kk_img, kk_rct)

        # 【追加機能7（独自）】アイテムの表示・取得判定とシールドバリアの描画
        if item_img is not None and item_rct is not None:
            screen.blit(item_img, item_rct)
            if kk_rct.colliderect(item_rct):
                shield_tmr = 150  # 3秒間（50fps × 3秒 = 150フレーム）シールド有効
                item_img, item_rct = None, None
        if shield_tmr > 0:
            pg.draw.circle(screen, (0, 200, 255), kk_rct.center, 45, 4)
            shield_tmr -= 1

        # 【追加機能2】時間経過に応じた爆弾のサイズ・加速度インデックスの取得
        idx = min(tmr // 500, 9)
        bb_img = bb_imgs[idx]

        # 【練習問題2〜4・追加機能1,2,4,6,7】全爆弾の衝突判定・追従・拡大加速・壁反射・描画
        for bomb in bombs:
            bb_rct, vx, vy = bomb

            # 【練習問題4・追加機能1・追加機能7】シールド無敵中以外の衝突判定とゲームオーバー表示
            if shield_tmr == 0 and kk_rct.colliderect(bb_rct):
                gameover(screen)
                return

            # 【追加機能4】こうかとんへの追従方向計算
            vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))

            # 【追加機能2】時間経過による爆弾の拡大と加速の適用
            avx = vx * bb_accs[idx]
            avy = vy * bb_accs[idx]
            bb_rct.width = bb_img.get_rect().width
            bb_rct.height = bb_img.get_rect().height

            # 【練習問題2・3】爆弾の移動と画面端での反射
            bb_rct.move_ip(avx, avy)
            yoko, tate = check_bound(bb_rct)
            if not yoko:
                vx *= -1
            if not tate:
                vy *= -1
            bomb[1], bomb[2] = vx, vy
            screen.blit(bb_img, bb_rct)

        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()