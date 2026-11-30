# -*- coding: utf-8 -*-
"""
生成《专注自习室预约管理系统详细设计说明书》Word文档
"""
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT


def set_heading_style(paragraph):
    """设置节标题样式：小4号黑体，不加粗，缩进左右0字符，段前段后0行，固定1.5倍行距"""
    paragraph_format = paragraph.paragraph_format
    paragraph_format.left_indent = Cm(0)
    paragraph_format.right_indent = Cm(0)
    paragraph_format.space_before = Pt(0)
    paragraph_format.space_after = Pt(0)
    paragraph_format.line_spacing = 1.5
    paragraph_format.first_line_indent = Cm(0)

    for run in paragraph.runs:
        run.font.size = Pt(12)  # 小四号
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        run.bold = False


def set_body_style(paragraph):
    """设置正文样式：小4号宋体，不加粗，首行缩进2字符，段前段后0行，固定1.5倍行距"""
    paragraph_format = paragraph.paragraph_format
    paragraph_format.left_indent = Cm(0)
    paragraph_format.right_indent = Cm(0)
    paragraph_format.space_before = Pt(0)
    paragraph_format.space_after = Pt(0)
    paragraph_format.line_spacing = 1.5
    paragraph_format.first_line_indent = Cm(0.74)  # 2个字符约0.74厘米（小四号）

    for run in paragraph.runs:
        run.font.size = Pt(12)  # 小四号
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        run.bold = False


def add_heading(doc, text):
    """添加节标题"""
    p = doc.add_paragraph(text)
    set_heading_style(p)
    return p


def add_body(doc, text):
    """添加正文段落"""
    p = doc.add_paragraph(text)
    set_body_style(p)
    return p


def add_table(doc, headers, rows, title=None):
    """添加表格"""
    if title:
        p = doc.add_paragraph(title)
        set_body_style(p)

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = 'Table Grid'

    # 表头
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.font.size = Pt(12)
                run.font.name = '宋体'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                run.bold = True

    # 数据行
    for row_idx, row_data in enumerate(rows):
        for col_idx, cell_text in enumerate(row_data):
            cell = table.rows[row_idx + 1].cells[col_idx]
            cell.text = str(cell_text)
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(12)
                    run.font.name = '宋体'
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
                    run.bold = False

    return table


def generate_document():
    doc = Document()

    # 设置默认字体
    doc.styles['Normal'].font.name = '宋体'
    doc.styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    doc.styles['Normal'].font.size = Pt(12)

    # ========== 封面 ==========
    for _ in range(4):
        doc.add_paragraph()

    p = doc.add_paragraph('《详细设计说明书》')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(22)
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        run.bold = True

    doc.add_paragraph()

    p = doc.add_paragraph('课程名称： 《软件工程》')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(14)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    p = doc.add_paragraph('学号：_______________')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(14)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    p = doc.add_paragraph('姓名：_______________')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(14)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    p = doc.add_paragraph('班级：_______________')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(14)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    doc.add_paragraph()
    p = doc.add_paragraph('软件教研室制')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(14)
        run.font.name = '宋体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')

    # 分页
    doc.add_page_break()

    # ========== 正文标题 ==========
    p = doc.add_paragraph('"专注自习室预约管理系统"详细设计说明书')
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in p.runs:
        run.font.size = Pt(16)
        run.font.name = '黑体'
        run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        run.bold = True

    doc.add_paragraph()

    # ========== 1. 引言 ==========
    add_heading(doc, '1.引言')

    add_heading(doc, '1.1编写目的')
    add_body(doc, '本文档是专注自习室预约管理系统的详细设计说明，是程序员代码编写的基础。本文档的读者是软件设计人员和程序开发人员。文档详细描述了系统各模块的设计思路、功能说明、流程逻辑和接口设计，为后续的编码实现和测试提供依据。')

    add_heading(doc, '1.2背景')
    add_body(doc, '①待开发的软件系统名称：专注自习室预约管理系统。')
    add_body(doc, '②本项目的任务提出者：高校软件技术专业毕业设计课题。')
    add_body(doc, '③开发者：XXX。')
    add_body(doc, '④用户：高校学生和自习室管理人员。')
    add_body(doc, '⑤实现该软件的计算中心或计算机网络：基于Web的B/S架构系统，部署在本地服务器。')

    add_heading(doc, '1.3参考资料')
    add_body(doc, '①GB/T8567-2006《计算机软件文档编制规范》。')
    add_body(doc, '②《"专注自习室预约管理系统"软件需求说明书》。')
    add_body(doc, '③《"专注自习室预约管理系统"概要设计说明书》。')
    add_body(doc, '④Flask官方文档：https://flask.palletsprojects.com/')
    add_body(doc, '⑤SQLAlchemy官方文档：https://www.sqlalchemy.org/')

    # ========== 2. 程序系统的结构 ==========
    add_heading(doc, '2.程序系统的结构')
    add_body(doc, '专注自习室预约管理系统采用前后端分离的MVC架构，基于Flask框架开发，使用SQLite作为数据库。系统包含用户端和管理端两大子系统，各模块通过统一的服务层进行数据交互。系统所包含的单元文件名称及其程序层次结构见表2-1。')

    headers = ['子系统名称', '模块名称', '程序层次结构']
    rows = [
        ['用户管理', '用户登录', '登录验证→Session存储→权限判断'],
        ['用户管理', '用户注册', '表单验证→数据写入→自动登录'],
        ['用户管理', '用户信息管理', '资料修改→密码修改→头像上传'],
        ['自习室管理', '自习室信息管理', '列表展示→详情查看→状态查询'],
        ['自习室管理', '座位信息管理', '座位列表→实时状态→预约查询'],
        ['预约管理', '预约座位', '时间选择→冲突检测→创建预约'],
        ['预约管理', '预约信息管理', '预约列表→取消预约→修改预约'],
        ['专注计时', '专注开始/结束', '计时启动→实时更新→结束结算'],
        ['专注计时', '专注记录管理', '历史记录→数据统计→排行榜'],
        ['评价管理', '评价提交', '评分输入→内容验证→敏感词过滤'],
        ['评价管理', '评价信息管理', '评价列表→评价删除→评价展示'],
        ['公告管理', '公告信息管理', '公告列表→公告详情→置顶排序'],
        ['系统管理', '用户权限管理', '角色判断→权限控制→状态管理'],
        ['系统管理', '违规处理', '爽约检测→违规记录→处理结算'],
        ['系统管理', '操作日志', '行为记录→日志查询→审计追踪'],
    ]
    add_table(doc, headers, rows, '表2-1 程序层次结构表')

    add_body(doc, '"预约管理"模块是系统的核心模块，其层次结构如图2-1所示。其他程序模块的层次结构在此从略。')
    add_body(doc, '图2-1 "预约管理"程序层次结构（略）')

    # ========== 3. 程序（预约管理）设计说明 ==========
    add_heading(doc, '3.程序（预约管理）设计说明')

    add_heading(doc, '3.1程序描述')
    add_body(doc, '"预约管理"模块是专注自习室预约管理系统的核心模块，它与"自习室管理"、"专注计时"、"评价管理"等模块有着密切的联系。用户通过预约管理模块选择自习室和座位，并预约使用时间段。预约成功后，用户可以在预约时间内开始专注计时，预约完成后可以对自习室进行评价。该模块也是用户使用最频繁的模块之一。')

    add_heading(doc, '3.2功能')
    add_body(doc, '本模块的功能描述见表3-1。')

    headers = ['项目', '内容']
    rows = [
        ['设计者', 'XXX'],
        ['设计日期', '2024年X月X日'],
        ['程序名称', '预约管理'],
        ['标识符', 'Reservation'],
        ['相关数据库表', '预约信息表、座位信息表、用户信息表'],
        ['输入', '座位编号、预约日期、开始时间、预约时长'],
        ['输出', '预约成功提示、预约列表信息、预约详情信息'],
        ['程序处理说明',
         '1、调用方法创建预约窗体\n'
         '2、从座位信息表中获取座位状态，展示可用座位\n'
         '3、用户选择座位、日期和时间段后，进行时间冲突检测\n'
         '4、检测通过后，在预约信息表中创建预约记录\n'
         '5、更新座位状态为已占用\n'
         '6、记录操作日志\n'
         '7、用户可在个人中心查看预约列表，支持取消和修改预约'],
    ]
    add_table(doc, headers, rows, '表3-1 "预约管理"模块功能描述')

    add_heading(doc, '3.3性能')
    add_body(doc, '本模块对程序性能要求如下：')
    add_body(doc, '①预约创建响应时间应在2秒以内；')
    add_body(doc, '②支持多用户同时预约，保证数据一致性；')
    add_body(doc, '③座位状态实时刷新，延迟不超过60秒；')
    add_body(doc, '④支持分页查询，每页加载时间不超过1秒。')

    add_heading(doc, '3.4输入项')
    add_body(doc, '①座位编号：整型，必填，对应座位表的主键ID；')
    add_body(doc, '②预约日期：日期型，必填，格式为YYYY-MM-DD，不能早于当前日期，不能超过7天后；')
    add_body(doc, '③开始时间：时间型，必填，格式为HH:MM，不能早于当前时间；')
    add_body(doc, '④预约时长：整型，必填，单位为分钟，范围为30分钟至4小时（可配置）。')

    add_heading(doc, '3.5输出项')
    add_body(doc, '①预约成功提示信息及预约详情；')
    add_body(doc, '②预约列表数据，包含预约状态、时间、座位信息等；')
    add_body(doc, '③时间冲突时返回错误提示信息；')
    add_body(doc, '④座位不可用时返回错误提示信息。')

    add_heading(doc, '3.6算法')
    add_body(doc, '本模块主要采用以下算法：')
    add_body(doc, '①时间冲突检测算法：通过比较预约时间段的重叠性判断是否冲突，判断条件为：新预约开始时间 < 已有预约结束时间 AND 新预约结束时间 > 已有预约开始时间；')
    add_body(doc, '②座位状态刷新算法：根据当前时间和预约记录动态计算座位状态，实时更新可用/占用状态；')
    add_body(doc, '③爽约判定算法：预约开始后超过设定时间（默认15分钟）未开始专注则判定为爽约。')

    add_heading(doc, '3.7流程逻辑')
    add_body(doc, '"预约管理"程序流程的流程图，如图3-1所示。')
    add_body(doc, '用户进入自习室详情页→查看座位状态→选择可用座位→填写预约时间→系统检测时间冲突→冲突则提示错误→无冲突则创建预约记录→更新座位状态→记录操作日志→返回预约成功。')
    add_body(doc, '图3-1 "预约管理"模块程序流程图（略）')

    add_heading(doc, '3.8接口')
    add_body(doc, '"预约管理"模块的界面接口，如图3-2所示。')
    add_body(doc, '图3-2 "预约管理"模块界面图（略）')
    add_body(doc, '该模块与主模块及其他模块的接口关系如下：')
    add_body(doc, '①该模块由用户端路由调用，生成预约页面，供用户操作；')
    add_body(doc, '②该模块直接调用数据库连接模块，取得数据库连接，操作预约表和座位表；')
    add_body(doc, '③该模块调用座位服务模块，进行座位状态查询和更新；')
    add_body(doc, '④该模块调用日志服务模块，记录用户操作行为；')
    add_body(doc, '⑤该模块与专注计时模块关联，预约成功后可启动专注计时。')

    add_heading(doc, '3.9存储分配')
    add_body(doc, '本模块使用SQLite数据库存储，主要存储分配如下：')
    add_body(doc, '①预约信息表（reservation）：存储预约记录，包括用户ID、座位ID、开始时间、结束时间、时长、状态等字段；')
    add_body(doc, '②座位信息表（seat）：存储座位信息，包括自习室ID、座位编号、状态等字段；')
    add_body(doc, '③系统配置表（system_config）：存储预约相关配置参数，如最大预约时长、爽约判定时间等。')

    add_heading(doc, '3.10注释设计')
    add_body(doc, '①加在程序单元首部，说明本程序的功能、输入输出参数；')
    add_body(doc, '②对程序中的变量命名、含义和范围进行注释；')
    add_body(doc, '③对程序中的函数或过程所起的作用进行注释，包括参数说明和返回值说明；')
    add_body(doc, '④对关键业务逻辑（如时间冲突检测、状态转换）添加详细注释。')

    add_heading(doc, '3.11限制条件')
    add_body(doc, '①用户最多只能同时有2个进行中的预约；')
    add_body(doc, '②单次预约时长不得少于30分钟，不得超过4小时（可配置）；')
    add_body(doc, '③预约时间不能超过未来7天；')
    add_body(doc, '④只有待开始和进行中的预约可以修改或取消；')
    add_body(doc, '⑤座位处于维护状态时不可预约。')

    add_heading(doc, '3.12测试计划')
    add_body(doc, '①若"开始时间"或"时长"输入项为空或格式错误，应提示相应的错误信息。若是，则满足要求。')
    add_body(doc, '②若选择的座位在所选时间段内已被预约，应提示"该时段座位已被预约"的信息。若是，则满足要求。')
    add_body(doc, '③若用户已有时间重叠的预约，应提示"您已有一个时间重叠的预约"的信息。若是，则满足要求。')
    add_body(doc, '④若预约时长超出允许范围，应提示相应的错误信息。若是，则满足要求。')
    add_body(doc, '⑤若预约时间早于当前时间或超过7天，应提示相应的错误信息。若是，则满足要求。')
    add_body(doc, '⑥若座位处于维护状态，应提示"座位当前不可预约"的信息。若是，则满足要求。')
    add_body(doc, '⑦若出现读、写数据库错误，应提示无法连接数据库的具体原因。若是，则满足要求。')

    # ========== 4. 程序（用户登录）设计说明 ==========
    add_heading(doc, '4.程序（用户登录）设计说明')

    add_heading(doc, '4.1功能')
    add_body(doc, '本模块的功能描述见表4-1。')

    headers = ['项目', '内容']
    rows = [
        ['设计者', 'XXX'],
        ['设计日期', '2024年X月X日'],
        ['程序名称', '用户登录'],
        ['标识符', 'Login'],
        ['相关数据库表', '用户信息表'],
        ['输入', '用户名、用户密码'],
        ['输出', '登录成功跳转首页、登录失败提示信息、用户信息'],
        ['程序处理说明',
         '1、调用方法创建登录窗体\n'
         '2、用户输入用户名和密码\n'
         '3、从用户信息表中查询匹配的用户记录\n'
         '4、IF 找不到用户 THEN\n'
         '   提示"用户名或密码错误"\n'
         'ELSE IF 用户状态为禁用 THEN\n'
         '   提示"账号已被禁用，请联系管理员"\n'
         'ELSE\n'
         '   保存用户信息到Session\n'
         '   记录登录日志\n'
         '   根据角色跳转到对应页面\n'
         'ENDIF'],
    ]
    add_table(doc, headers, rows, '表4-1 "用户登录"模块功能描述')

    add_heading(doc, '4.2输入项')
    add_body(doc, '①用户名：字符型，必填，长度3-20个字符；')
    add_body(doc, '②用户密码：字符型，必填，长度至少6位；')
    add_body(doc, '③数据文件：用户信息表（user）。')

    add_heading(doc, '4.3输出项')
    add_body(doc, '①"用户名或密码错误"提示信息；')
    add_body(doc, '②"账号已被禁用，请联系管理员"提示信息；')
    add_body(doc, '③登录成功后跳转到系统首页或管理后台；')
    add_body(doc, '④用户基本信息存储到Session中。')

    add_heading(doc, '4.4流程逻辑')
    add_body(doc, '"用户登录"程序流程图，如图4-1所示。')
    add_body(doc, '用户打开登录页→输入用户名和密码→点击登录→系统验证用户名是否存在→不存在则提示错误→存在则验证密码是否正确→错误则提示错误→正确则检查用户状态→禁用则提示禁用信息→正常则保存Session→记录日志→跳转首页。')
    add_body(doc, '图4-1 "用户登录"模块程序流程图（略）')

    # ========== 5. 程序（专注计时）设计说明 ==========
    add_heading(doc, '5.程序（专注计时）设计说明')

    add_heading(doc, '5.1功能')
    add_body(doc, '本模块的功能描述见表5-1。')

    headers = ['项目', '内容']
    rows = [
        ['设计者', 'XXX'],
        ['设计日期', '2024年X月X日'],
        ['程序名称', '专注计时'],
        ['标识符', 'Focus'],
        ['相关数据库表', '专注记录表、预约信息表'],
        ['输入', '预约编号、计划专注时长'],
        ['输出', '专注计时页面、专注记录列表、专注统计数据、排行榜'],
        ['程序处理说明',
         '1、调用方法创建专注计时窗体\n'
         '2、用户在预约详情页点击开始专注\n'
         '3、验证预约状态是否为进行中\n'
         '4、验证当前时间是否在预约时间范围内\n'
         '5、创建专注记录，状态为进行中\n'
         '6、前端页面实时倒计时显示\n'
         '7、用户结束专注时，计算实际专注时长\n'
         '8、更新专注记录状态和实际时长\n'
         '9、记录操作日志'],
    ]
    add_table(doc, headers, rows, '表5-1 "专注计时"模块功能描述')

    add_heading(doc, '5.2输入项')
    add_body(doc, '①预约编号：整型，可选，关联到具体的预约记录；')
    add_body(doc, '②计划专注时长：整型，必填，单位为分钟，范围为5-240分钟（可配置）；')
    add_body(doc, '③数据文件：专注记录表（focus_session）。')

    add_heading(doc, '5.3输出项')
    add_body(doc, '①专注开始成功提示及专注记录信息；')
    add_body(doc, '②专注结束时返回实际专注时长和统计数据；')
    add_body(doc, '③专注历史记录列表，支持分页查询；')
    add_body(doc, '④专注时长统计数据，包括本周、本月累计时长；')
    add_body(doc, '⑤学习排行榜数据，按周/月维度统计排名。')

    add_heading(doc, '5.4流程逻辑')
    add_body(doc, '"专注计时"程序流程图，如图5-1所示。')
    add_body(doc, '用户进入预约详情→点击开始专注→系统验证预约状态→验证通过则创建专注记录→前端启动倒计时→用户可暂停或结束→结束时计算实际时长→更新记录状态→刷新统计数据→返回结果。')
    add_body(doc, '图5-1 "专注计时"模块程序流程图（略）')

    # ========== 6. 程序（评价管理）设计说明 ==========
    add_heading(doc, '6.程序（评价管理）设计说明')

    add_heading(doc, '6.1功能')
    add_body(doc, '本模块的功能描述见表6-1。')

    headers = ['项目', '内容']
    rows = [
        ['设计者', 'XXX'],
        ['设计日期', '2024年X月X日'],
        ['程序名称', '评价管理'],
        ['标识符', 'Review'],
        ['相关数据库表', '评价信息表、预约信息表、敏感词表'],
        ['输入', '预约编号、评分、评价内容'],
        ['输出', '评价成功提示、评价列表、平均评分'],
        ['程序处理说明',
         '1、调用方法创建评价窗体\n'
         '2、用户在已完成的预约上点击评价\n'
         '3、用户选择评分（1-5星）并填写评价内容\n'
         '4、验证评价内容是否为空\n'
         '5、进行敏感词过滤检测\n'
         '6、检测通过后创建评价记录\n'
         '7、记录操作日志\n'
         '8、在自习室详情页展示评价列表和平均评分'],
    ]
    add_table(doc, headers, rows, '表6-1 "评价管理"模块功能描述')

    add_heading(doc, '6.2输入项')
    add_body(doc, '①预约编号：整型，必填，关联到已完成的预约记录；')
    add_body(doc, '②评分：整型，必填，范围1-5；')
    add_body(doc, '③评价内容：文本型，必填，不能为空；')
    add_body(doc, '④数据文件：评价信息表（review）、敏感词表（sensitive_word）。')

    add_heading(doc, '6.3输出项')
    add_body(doc, '①"评价成功"提示信息；')
    add_body(doc, '②"评价内容包含敏感词，请修改"提示信息；')
    add_body(doc, '③评价列表数据，包含用户信息、评分、内容、时间等；')
    add_body(doc, '④自习室平均评分。')

    add_heading(doc, '6.4流程逻辑')
    add_body(doc, '"评价管理"程序流程图，如图6-1所示。')
    add_body(doc, '用户查看预约记录→点击评价按钮→进入评价页面→选择评分→填写评价内容→提交评价→系统验证内容非空→敏感词检测→包含敏感词则提示错误→通过则创建评价记录→记录日志→返回成功。')
    add_body(doc, '图6-1 "评价管理"模块程序流程图（略）')

    # ========== 7. 程序（系统管理）设计说明 ==========
    add_heading(doc, '7.程序（系统管理）设计说明')

    add_heading(doc, '7.1功能')
    add_body(doc, '本模块的功能描述见表7-1。')

    headers = ['项目', '内容']
    rows = [
        ['设计者', 'XXX'],
        ['设计日期', '2024年X月X日'],
        ['程序名称', '系统管理'],
        ['标识符', 'Admin'],
        ['相关数据库表', '用户表、自习室表、座位表、公告表、违规表、日志表、敏感词表'],
        ['输入', '管理员账号、各项管理操作指令'],
        ['输出', '系统概览数据、用户管理、自习室管理、预约管理、违规处理、日志查询'],
        ['程序处理说明',
         '1、管理员登录系统后台\n'
         '2、查看系统数据概览（用户数、预约数、违规率等）\n'
         '3、用户管理：查看用户列表、启用/禁用用户\n'
         '4、自习室管理：增删改查自习室信息\n'
         '5、座位管理：添加/删除座位、设置座位状态\n'
         '6、预约管理：查看所有预约、取消预约、标记爽约\n'
         '7、违规处理：查看违规记录、处理违规\n'
         '8、公告管理：发布、编辑、删除公告\n'
         '9、敏感词管理：添加、删除敏感词\n'
         '10、操作日志：查看系统操作记录\n'
         '11、数据导出：导出预约和用户数据到Excel'],
    ]
    add_table(doc, headers, rows, '表7-1 "系统管理"模块功能描述')

    add_heading(doc, '7.2输入项')
    add_body(doc, '①管理员账号信息：用户名、密码；')
    add_body(doc, '②自习室信息：名称、描述、位置、容量、封面图；')
    add_body(doc, '③座位信息：所属自习室、座位编号、状态；')
    add_body(doc, '④公告信息：标题、内容、是否置顶、是否启用；')
    add_body(doc, '⑤敏感词：词语、危险等级；')
    add_body(doc, '⑥数据文件：用户表、自习室表、座位表、预约表、违规表、日志表等。')

    add_heading(doc, '7.3输出项')
    add_body(doc, '①系统概览统计数据和图表；')
    add_body(doc, '②各管理模块的列表数据，支持分页和筛选；')
    add_body(doc, '③操作结果提示信息（成功/失败）；')
    add_body(doc, '④Excel导出文件。')

    add_heading(doc, '7.4流程逻辑')
    add_body(doc, '"系统管理"程序流程图，如图7-1所示。')
    add_body(doc, '管理员登录后台→进入仪表盘查看统计→选择管理模块→执行增删改查操作→系统验证权限→执行数据库操作→记录操作日志→返回操作结果。')
    add_body(doc, '图7-1 "系统管理"模块程序流程图（略）')

    # 保存文档
    output_path = r'e:\bysj\2\自习室\专注自习室预约管理系统详细设计说明书.docx'
    doc.save(output_path)
    print(f'文档已生成：{output_path}')
    return output_path


if __name__ == '__main__':
    generate_document()
