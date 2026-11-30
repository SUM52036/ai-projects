# -*- coding: utf-8 -*-
"""简约版自习室管理系统数据流图"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, Rectangle, Polygon
import os

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

OUT_DIR = r"E:\bysj\2\自习室\流程图"
os.makedirs(OUT_DIR, exist_ok=True)


def ext(ax, x, y, text, w=1.6, h=0.7):
    ax.add_patch(Ellipse((x, y), w, h, fill=False, edgecolor="black", lw=1.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=11)

def proc(ax, x, y, text, w=2.2, h=0.65):
    ax.add_patch(Rectangle((x-w/2, y-h/2), w, h, fill=False, edgecolor="black", lw=1.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=10)

def store(ax, x, y, text, w=1.8, h=0.6):
    ax.add_patch(Rectangle((x-w/2, y-h/2), w, h, fill=False, edgecolor="black", lw=1.2))
    ax.plot([x-w/2, x-w/2], [y-h/2, y+h/2], "k", lw=1.2)
    ax.plot([x+w/2, x+w/2], [y-h/2, y+h/2], "k", lw=1.2)
    ax.text(x, y, text, ha="center", va="center", fontsize=9)

def judge(ax, x, y, text, w=1.8, h=0.9):
    pts = [(x, y+h/2), (x+w/2, y), (x, y-h/2), (x-w/2, y)]
    ax.add_patch(Polygon(pts, closed=True, fill=False, edgecolor="black", lw=1.2))
    ax.text(x, y, text, ha="center", va="center", fontsize=9.5)

def arr(ax, x1, y1, x2, y2, label=""):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle="->", color="black", lw=1.1))
    if label:
        ax.text((x1+x2)/2+0.12, (y1+y2)/2+0.08, label, fontsize=8.5)

def canvas(w, h, xmax, ymax):
    fig, ax = plt.subplots(figsize=(w, h), dpi=200)
    ax.set_xlim(0, xmax); ax.set_ylim(0, ymax)
    ax.set_aspect("equal"); ax.axis("off")
    return fig, ax


# ========== 图1 当前系统 预约选座 ==========
fig, ax = canvas(9, 6, 9, 6)
ext(ax, 1.2, 5.2, "学生")
proc(ax, 3.5, 5.2, "询问空位")
store(ax, 5.8, 5.2, "座位登记表")
ext(ax, 8.0, 5.2, "管理员")
judge(ax, 8.0, 3.8, "是否有空位", w=1.6, h=0.8)
proc(ax, 8.0, 2.4, "登记并分配座位")
store(ax, 5.8, 2.4, "预约登记本")
proc(ax, 3.5, 2.4, "告知无空位")

arr(ax, 2.0, 5.2, 2.4, 5.2)
arr(ax, 4.6, 5.2, 4.9, 5.2)
arr(ax, 6.7, 5.2, 7.2, 5.2)
arr(ax, 8.0, 4.85, 8.0, 4.2)
arr(ax, 8.0, 3.4, 8.0, 2.75, "是")
arr(ax, 7.2, 3.8, 4.4, 3.8, "否")
arr(ax, 3.5, 3.8, 3.5, 2.75)
arr(ax, 7.1, 2.4, 6.7, 2.4)
arr(ax, 5.8, 2.1, 1.2, 2.1)
arr(ax, 1.2, 2.1, 1.2, 4.85)

ax.set_title("图  当前系统的座位预约选座流程图", fontsize=12, pad=10)
plt.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "图1_当前系统_座位预约选座流程.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)


# ========== 图2 当前系统 签到签退 ==========
fig, ax = canvas(9, 6, 9, 6)
ext(ax, 1.2, 5.2, "学生")
proc(ax, 3.5, 5.2, "告知到场/离场")
store(ax, 5.8, 5.2, "签到签退表")
ext(ax, 8.0, 5.2, "管理员")
proc(ax, 8.0, 3.8, "登记并更新座位")
judge(ax, 8.0, 2.4, "是否超时未到", w=1.7, h=0.8)
proc(ax, 5.2, 1.0, "记录违规")
store(ax, 2.5, 1.0, "违规记录本")

arr(ax, 2.0, 5.2, 2.4, 5.2)
arr(ax, 4.6, 5.2, 4.9, 5.2)
arr(ax, 6.7, 5.2, 7.2, 5.2)
arr(ax, 8.0, 4.85, 8.0, 4.15)
arr(ax, 8.0, 3.45, 8.0, 2.8)
arr(ax, 7.15, 2.4, 3.5, 2.4, "否")
arr(ax, 8.0, 2.0, 5.2, 1.3, "是")
arr(ax, 4.3, 1.0, 3.4, 1.0)
arr(ax, 2.5, 1.3, 1.2, 2.5)
arr(ax, 1.2, 2.5, 1.2, 4.85)

ax.set_title("图  当前系统的签到签退流程图", fontsize=12, pad=10)
plt.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "图2_当前系统_签到签退流程.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)


# ========== 图3 新系统 线上预约 ==========
fig, ax = canvas(10, 7, 10, 7)
ext(ax, 1.0, 6.2, "学生")
proc(ax, 1.0, 5.0, "登录并选座选时段")
judge(ax, 3.8, 5.0, "三项校验\n(状态/冲突/重叠)", w=2.2, h=1.1)
proc(ax, 7.0, 5.0, "创建预约并锁定座位")
proc(ax, 7.0, 3.6, "刷新座位状态+记日志")

store(ax, 1.0, 2.2, "用户表", w=1.5)
store(ax, 3.5, 2.2, "座位表", w=1.5)
store(ax, 6.0, 2.2, "预约表", w=1.5)
store(ax, 8.5, 2.2, "操作日志表", w=1.7)

proc(ax, 3.8, 3.5, "提示错误返回", w=2.0, h=0.55)

arr(ax, 1.0, 5.85, 1.0, 5.35)
arr(ax, 2.1, 5.0, 2.7, 5.0)
arr(ax, 4.9, 5.0, 5.9, 5.0, "通过")
arr(ax, 3.8, 4.45, 3.8, 3.8, "不通过")
arr(ax, 2.8, 3.5, 1.0, 3.5)
arr(ax, 1.0, 3.5, 1.0, 5.0)
arr(ax, 7.0, 4.65, 7.0, 3.9)
arr(ax, 7.0, 3.3, 8.5, 1.9)
arr(ax, 7.0, 3.3, 6.0, 1.9)

ax.set_title("图  新系统的线上座位预约流程图", fontsize=12, pad=10)
plt.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "图3_新系统_线上座位预约流程.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)


# ========== 图4 新系统 签到签退 ==========
fig, ax = canvas(11, 7.5, 11, 7.5)
ext(ax, 1.0, 6.5, "学生")
proc(ax, 1.0, 5.3, "点击开始专注")
judge(ax, 3.8, 5.3, "预约进行中\n且在时段内?", w=2.2, h=1.1)
proc(ax, 7.0, 5.3, "创建专注会话")
proc(ax, 7.0, 3.9, "专注计时")
proc(ax, 7.0, 2.5, "结束记录时长")

# 右侧后台任务
proc(ax, 10.0, 5.3, "每60秒\n爽约检测", w=1.6, h=0.8)
judge(ax, 10.0, 3.6, "超15分钟\n无专注记录?", w=1.8, h=1.0)
proc(ax, 10.0, 1.8, "标记爽约\n释放座位", w=1.7, h=0.8)

store(ax, 3.8, 6.6, "预约表", w=1.5)
store(ax, 7.0, 6.6, "专注会话表", w=1.7)
store(ax, 10.0, 0.6, "违规表", w=1.5)

arr(ax, 1.0, 6.15, 1.0, 5.65)
arr(ax, 2.1, 5.3, 2.7, 5.3)
arr(ax, 4.9, 5.3, 6.1, 5.3, "是")
arr(ax, 7.0, 4.95, 7.0, 4.2)
arr(ax, 7.0, 3.55, 7.0, 2.8)
arr(ax, 3.8, 4.75, 2.0, 4.75, "否")
arr(ax, 2.0, 4.75, 1.0, 4.75)
arr(ax, 1.0, 4.75, 1.0, 5.3)

arr(ax, 10.0, 4.9, 10.0, 4.1)
arr(ax, 10.0, 3.1, 10.0, 2.2)

ax.set_title("图  新系统的签到签退流程图", fontsize=12, pad=10)
plt.tight_layout()
fig.savefig(os.path.join(OUT_DIR, "图4_新系统_签到签退流程.png"), bbox_inches="tight", facecolor="white")
plt.close(fig)

print("简约版4张图已生成：")
for f in sorted(os.listdir(OUT_DIR)):
    if f.endswith(".png"):
        print(" -", f)
