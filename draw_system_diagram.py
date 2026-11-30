import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'SimSun']
plt.rcParams['axes.unicode_minus'] = False

fig, ax = plt.subplots(1, 1, figsize=(14, 10))
ax.set_xlim(0, 14)
ax.set_ylim(0, 10)
ax.axis('off')

# 定义颜色
top_color = '#2b6cb0'
module_color = '#4299e1'
sub_color = '#90cdf4'
line_color = '#2d3748'

def draw_box(ax, x, y, w, h, text, color, fontsize=12, text_color='white'):
    box = FancyBboxPatch((x - w/2, y - h/2), w, h,
                         boxstyle="round,pad=0.05",
                         facecolor=color, edgecolor='#1a365d',
                         linewidth=1.5)
    ax.add_patch(box)
    ax.text(x, y, text, ha='center', va='center',
            fontsize=fontsize, color=text_color, fontweight='bold')

def draw_line(ax, x1, y1, x2, y2):
    ax.plot([x1, x2], [y1, y2], color=line_color, linewidth=1.5)

# 顶层：系统名称
draw_box(ax, 7, 9.3, 6, 0.7, '自习室预约管理系统', top_color, fontsize=16)

# 第一层：8个功能模块
modules = [
    ('用户管理', 1.2),
    ('自习室管理', 3.0),
    ('预约管理', 4.8),
    ('专注时长', 6.6),
    ('评价管理', 8.4),
    ('公告管理', 10.2),
    ('违规管理', 12.0),
    ('系统管理', 13.5)  # 放下面单独一行？不，8个太多了
]

# 调整：6个主模块 + 系统管理放底部
modules_top = [
    ('用户管理', 1.8, 7.5),
    ('自习室管理', 4.2, 7.5),
    ('预约管理', 6.6, 7.5),
    ('专注时长', 9.0, 7.5),
    ('评价管理', 11.4, 7.5),
    ('公告管理', 13.0, 7.5),  # 靠右
]

# 不对，重新布局
# 顶层：系统名称
# 第二层：6大功能模块（用户、自习室、预约、专注、评价、系统）
# 第三层：每个模块的子功能

# 重新设计布局
modules_layer2 = [
    ('用户管理模块', 1.8),
    ('自习室管理模块', 4.2),
    ('预约管理模块', 6.6),
    ('专注时长模块', 9.0),
    ('评价管理模块', 11.4),
    ('系统管理模块', 13.8),
]

# 连接线：从系统名称到每个模块
for name, x in modules_layer2:
    draw_line(ax, 7, 8.95, x, 7.95)
    draw_box(ax, x, 7.5, 2.0, 0.6, name, module_color, fontsize=11)

# 子功能模块（第三层）
# 用户管理子功能
user_subs = ['用户注册', '用户登录', '信息管理', '权限管理']
for i, sub in enumerate(user_subs):
    y = 6.2 - i * 0.6
    draw_line(ax, 1.8, 7.2, 1.8, y + 0.25)
    draw_box(ax, 1.8, y, 1.8, 0.45, sub, sub_color, fontsize=9, text_color='#1a365d')

# 自习室管理子功能
room_subs = ['自习室管理', '座位管理', '状态监控', '分类管理']
for i, sub in enumerate(room_subs):
    y = 6.2 - i * 0.6
    draw_line(ax, 4.2, 7.2, 4.2, y + 0.25)
    draw_box(ax, 4.2, y, 1.8, 0.45, sub, sub_color, fontsize=9, text_color='#1a365d')

# 预约管理子功能
reserve_subs = ['预约座位', '预约查询', '预约修改', '预约取消']
for i, sub in enumerate(reserve_subs):
    y = 6.2 - i * 0.6
    draw_line(ax, 6.6, 7.2, 6.6, y + 0.25)
    draw_box(ax, 6.6, y, 1.8, 0.45, sub, sub_color, fontsize=9, text_color='#1a365d')

# 专注时长子功能
focus_subs = ['开始专注', '结束专注', '专注记录', '数据统计']
for i, sub in enumerate(focus_subs):
    y = 6.2 - i * 0.6
    draw_line(ax, 9.0, 7.2, 9.0, y + 0.25)
    draw_box(ax, 9.0, y, 1.8, 0.45, sub, sub_color, fontsize=9, text_color='#1a365d')

# 评价管理子功能
review_subs = ['发表评价', '查看评价', '评价审核', '评分统计']
for i, sub in enumerate(review_subs):
    y = 6.2 - i * 0.6
    draw_line(ax, 11.4, 7.2, 11.4, y + 0.25)
    draw_box(ax, 11.4, y, 1.8, 0.45, sub, sub_color, fontsize=9, text_color='#1a365d')

# 系统管理子功能
sys_subs = ['用户管理', '公告管理', '违规管理', '系统设置', '日志管理', '敏感词管理']
for i, sub in enumerate(sys_subs):
    y = 6.2 - i * 0.55
    draw_line(ax, 13.8, 7.2, 13.8, y + 0.22)
    draw_box(ax, 13.8, y, 2.0, 0.4, sub, sub_color, fontsize=8.5, text_color='#1a365d')

# 底部标注
ax.text(7, 0.3, '图2-1  自习室预约管理系统结构图', ha='center', va='center',
        fontsize=12, color='#2d3748', fontweight='bold')

plt.tight_layout()
plt.savefig('system_structure.png', dpi=150, bbox_inches='tight', facecolor='white')
print('系统结构图已生成：system_structure.png')
