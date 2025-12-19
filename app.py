import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import os
import io
import base64

# 设置页面配置
st.set_page_config(
    page_title="采购需求统计管理系统",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 添加自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #0D47A1;
        margin-top: 1rem;
    }
    .stat-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 1.5rem;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    .stat-value {
        font-size: 2rem;
        font-weight: bold;
        color: #1E88E5;
    }
    .stat-label {
        font-size: 1rem;
        color: #424242;
    }
    .info-text {
        color: #333333;
    }
    .highlight {
        color: #1E88E5;
        font-weight: bold;
    }
    .rating-a {
        background-color: #81C784;
        padding: 2px 6px;
        border-radius: 4px;
        color: white;
        font-weight: bold;
    }
    .rating-b {
        background-color: #64B5F6;
        padding: 2px 6px;
        border-radius: 4px;
        color: white;
        font-weight: bold;
    }
    .rating-c {
        background-color: #FFB74D;
        padding: 2px 6px;
        border-radius: 4px;
        color: white;
        font-weight: bold;
    }
    .rating-d {
        background-color: #E57373;
        padding: 2px 6px;
        border-radius: 4px;
        color: white;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# 创建目录（如果不存在）
if not os.path.exists('data'):
    os.makedirs('data')

# 示例数据
@st.cache_data
def load_example_data():
    # 生成一些示例数据
    # 采购需求数据
    np.random.seed(42)
    n_rows = 100
    
    # 日期范围 - 最近两年的数据
    start_date = datetime.now() - timedelta(days=730)
    end_date = datetime.now()
    date_range = (end_date - start_date).days
    
    dates = [start_date + timedelta(days=np.random.randint(0, date_range)) for _ in range(n_rows)]
    dates.sort()
    
    # 项目名称
    project_prefixes = ["IT设备", "办公用品", "生产材料", "包装物料", "营销物料", "服务采购", "软件系统"]
    project_names = [f"{np.random.choice(project_prefixes)}采购项目-{i:03d}" for i in range(n_rows)]
    
    # 采购状态
    statuses = ["未开始", "进行中", "已完成", "已取消"]
    status_weights = [0.1, 0.3, 0.5, 0.1]
    procurement_status = np.random.choice(statuses, n_rows, p=status_weights)
    
    # 供应商
    suppliers = [f"供应商-{chr(65 + i%26)}{i//26}" for i in range(30)]
    supplier_names = np.random.choice(suppliers, n_rows)
    
    # 部门
    departments = ["生产部", "IT部", "财务部", "人力资源部", "市场部", "研发部"]
    department = np.random.choice(departments, n_rows)
    
    # 金额 - 范围从5000到500000
    amounts = np.random.randint(5000, 500000, n_rows)
    
    # 预计完成时间 - 从创建日期起1-90天
    expected_completion_dates = [d + timedelta(days=np.random.randint(30, 90)) for d in dates]
    
    # 实际完成时间 - 对于已完成的项目，在预计时间前后30天
    actual_completion_dates = []
    for i in range(n_rows):
        if procurement_status[i] == "已完成":
            days_diff = np.random.randint(-15, 45)  # 可能提前或延迟
            actual_completion_dates.append(expected_completion_dates[i] + timedelta(days=days_diff))
        else:
            actual_completion_dates.append(None)
    
    # 定价状态和完成时间
    pricing_statuses = ["未开始", "进行中", "已完成"]
    pricing_status_weights = [0.2, 0.2, 0.6]
    pricing_status = np.random.choice(pricing_statuses, n_rows, p=pricing_status_weights)
    
    pricing_completion_dates = []
    for i in range(n_rows):
        if pricing_status[i] == "已完成":
            days_after_creation = np.random.randint(5, 30)
            pricing_completion_dates.append(dates[i] + timedelta(days=days_after_creation))
        else:
            pricing_completion_dates.append(None)
    
    # 到货状态和时间
    delivery_statuses = ["未到货", "部分到货", "全部到货"]
    delivery_status_weights = [0.3, 0.3, 0.4]
    delivery_status = np.random.choice(delivery_statuses, n_rows, p=delivery_status_weights)
    
    delivery_dates = []
    delivery_percentages = []
    for i in range(n_rows):
        if delivery_status[i] == "未到货":
            delivery_dates.append(None)
            delivery_percentages.append(0)
        elif delivery_status[i] == "部分到货":
            if pricing_completion_dates[i]:
                days_after_pricing = np.random.randint(15, 60)
                delivery_dates.append(pricing_completion_dates[i] + timedelta(days=days_after_pricing))
            else:
                delivery_dates.append(None)
            delivery_percentages.append(np.random.randint(10, 90))
        else:  # "全部到货"
            if pricing_completion_dates[i]:
                days_after_pricing = np.random.randint(30, 90)
                delivery_dates.append(pricing_completion_dates[i] + timedelta(days=days_after_pricing))
            else:
                delivery_dates.append(None)
            delivery_percentages.append(100)
    
    # 发票状态
    invoice_statuses = ["未开具", "部分开具", "全部开具"]
    invoice_status_weights = [0.4, 0.3, 0.3]
    invoice_status = np.random.choice(invoice_statuses, n_rows, p=invoice_status_weights)
    
    invoiced_amounts = []
    last_invoice_dates = []
    for i in range(n_rows):
        if invoice_status[i] == "未开具":
            invoiced_amounts.append(0)
            last_invoice_dates.append(None)
        elif invoice_status[i] == "部分开具":
            invoiced_amounts.append(int(amounts[i] * np.random.uniform(0.1, 0.9)))
            if delivery_dates[i]:
                days_after_delivery = np.random.randint(5, 30)
                last_invoice_dates.append(delivery_dates[i] + timedelta(days=days_after_delivery))
            else:
                last_invoice_dates.append(None)
        else:  # "全部开具"
            invoiced_amounts.append(amounts[i])
            if delivery_dates[i]:
                days_after_delivery = np.random.randint(10, 45)
                last_invoice_dates.append(delivery_dates[i] + timedelta(days=days_after_delivery))
            else:
                last_invoice_dates.append(None)
    
    # 创建DataFrame
    data = {
        "采购编号": [f"PO-{2023-1+i//50}-{i%50+1:04d}" for i in range(n_rows)],
        "项目名称": project_names,
        "创建日期": dates,
        "采购状态": procurement_status,
        "采购金额": amounts,
        "供应商名称": supplier_names,
        "采购部门": department,
        "预计完成日期": expected_completion_dates,
        "实际完成日期": actual_completion_dates,
        "定价状态": pricing_status,
        "定价完成日期": pricing_completion_dates,
        "到货状态": delivery_status,
        "到货日期": delivery_dates,
        "到货比例": delivery_percentages,
        "发票状态": invoice_status,
        "已开发票金额": invoiced_amounts,
        "最近发票日期": last_invoice_dates,
    }
    
    df = pd.DataFrame(data)
    
    # 添加年份、季度和月份列
    df['年份'] = df['创建日期'].dt.year
    df['季度'] = df['创建日期'].dt.quarter
    df['月份'] = df['创建日期'].dt.month
    
    # 确保日期格式正确
    date_columns = ['创建日期', '预计完成日期', '实际完成日期', '定价完成日期', '到货日期', '最近发票日期']
    for col in date_columns:
        df[col] = pd.to_datetime(df[col])
    
    return df

# 导入/加载数据
def load_data():
    # 检查是否有保存的数据
    if os.path.exists('data/procurement_data.csv'):
        try:
            return pd.read_csv('data/procurement_data.csv', parse_dates=['创建日期', '预计完成日期', '实际完成日期', 
                                                              '定价完成日期', '到货日期', '最近发票日期'])
        except Exception as e:
            st.error(f"加载数据失败: {e}")
            return load_example_data()
    else:
        # 如果没有保存的数据，返回示例数据
        return load_example_data()

# 初始化会话状态
if 'data' not in st.session_state:
    st.session_state.data = load_data()

# 下载数据功能
def get_download_link(df, filename, text):
    csv = df.to_csv(index=False)
    b64 = base64.b64encode(csv.encode()).decode()
    href = f'<a href="data:file/csv;base64,{b64}" download="{filename}">{text}</a>'
    return href

# 评级格式化函数
def format_rating(rating):
    if rating == 'A':
        return '<span class="rating-a">A</span>'
    elif rating == 'B':
        return '<span class="rating-b">B</span>'
    elif rating == 'C':
        return '<span class="rating-c">C</span>'
    else:
        return '<span class="rating-d">D</span>'

# 侧边栏菜单
st.sidebar.markdown('<div class="main-header">采购需求统计管理系统</div>', unsafe_allow_html=True)
menu = st.sidebar.selectbox(
    "导航菜单",
    ["首页", "数据导入与管理", "进度统计分析", "供应商管理", "月度采购统计", "查询与导出"]
)

# 根据菜单选择显示不同的页面内容
if menu == "首页":
    st.markdown('<div class="main-header">采购需求完成情况统计管理系统</div>', unsafe_allow_html=True)
    
    # 总览数据
    df = st.session_state.data
    
    # 计算关键指标
    total_procurement = len(df)
    completed_procurement = len(df[df['采购状态'] == '已完成'])
    completion_rate = completed_procurement / total_procurement * 100 if total_procurement > 0 else 0
    
    total_amount = df['采购金额'].sum()
    completed_amount = df[df['采购状态'] == '已完成']['采购金额'].sum()
    
    pricing_completed = len(df[df['定价状态'] == '已完成'])
    pricing_completion_rate = pricing_completed / total_procurement * 100 if total_procurement > 0 else 0
    
    delivery_completed = len(df[df['到货状态'] == '全部到货'])
    delivery_completion_rate = delivery_completed / total_procurement * 100 if total_procurement > 0 else 0
    
    invoice_completed = len(df[df['发票状态'] == '全部开具'])
    invoice_completion_rate = invoice_completed / total_procurement * 100 if total_procurement > 0 else 0
    
    # 显示主要统计数据卡片
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{total_procurement}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">采购需求总数</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col2:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{completed_procurement}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">已完成采购数量</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col3:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{completion_rate:.1f}%</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">完成率</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{pricing_completion_rate:.1f}%</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">定价完成率</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col2:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{delivery_completion_rate:.1f}%</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">到货完成率</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col3:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{invoice_completion_rate:.1f}%</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">发票开具完成率</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown('<div class="sub-header">采购金额总览</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{total_amount:,.0f}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">总采购金额 (元)</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col2:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{completed_amount:,.0f}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">已完成采购金额 (元)</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
    
    # 图表展示
    st.markdown('<div class="sub-header">采购状态分布</div>', unsafe_allow_html=True)
    status_counts = df['采购状态'].value_counts().reset_index()
    status_counts.columns = ['采购状态', '数量']
    
    fig = px.pie(status_counts, names='采购状态', values='数量', 
                 color='采购状态', 
                 color_discrete_map={
                     '未开始': '#FFB74D',
                     '进行中': '#64B5F6',
                     '已完成': '#81C784',
                     '已取消': '#E57373'
                 })
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # 按月份/季度分布
    col1, col2 = st.columns(2)
    with col1:
        st.markdown('<div class="sub-header">按月份分布</div>', unsafe_allow_html=True)
        monthly_data = df.groupby('月份').size().reset_index(name='数量')
        fig = px.bar(monthly_data, x='月份', y='数量', 
                     labels={'月份': '月份', '数量': '采购需求数量'})
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
        
    with col2:
        st.markdown('<div class="sub-header">按季度分布</div>', unsafe_allow_html=True)
        quarterly_data = df.groupby('季度').size().reset_index(name='数量')
        fig = px.bar(quarterly_data, x='季度', y='数量', 
                     labels={'季度': '季度', '数量': '采购需求数量'},
                     color='数量',
                     color_continuous_scale=px.colors.sequential.Blues)
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)

elif menu == "数据导入与管理":
    st.markdown('<div class="main-header">数据导入与管理</div>', unsafe_allow_html=True)
    
    # 上传数据文件
    st.markdown('<div class="sub-header">导入数据</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader("上传CSV或Excel文件", type=["csv", "xlsx"])
    
    if uploaded_file is not None:
        try:
            # 判断文件类型
            if uploaded_file.name.endswith('.csv'):
                data = pd.read_csv(uploaded_file)
            else:
                data = pd.read_excel(uploaded_file)
                
            # 显示上传的数据预览
            st.markdown('<div class="sub-header">数据预览</div>', unsafe_allow_html=True)
            st.write(data.head())
            
            # 将数据转换为系统标准格式的选项
            st.markdown('<div class="sub-header">数据映射</div>', unsafe_allow_html=True)
            st.write("请将上传的数据列映射到系统标准列名")
            
            # 系统标准列名 
            standard_columns = ["采购编号", "项目名称", "创建日期", "采购状态", "采购金额", 
                              "供应商名称", "采购部门", "预计完成日期"]
            
            # 创建映射字典
            column_mapping = {}
            for std_col in standard_columns:
                column_mapping[std_col] = st.selectbox(
                    f"选择匹配'{std_col}'的列:", 
                    ["不映射"] + list(data.columns),
                    key=f"map_{std_col}"
                )
            
            # 确认导入
            if st.button("确认导入"):
                # 创建新的DataFrame
                new_data = pd.DataFrame()
                
                # 根据映射填充数据
                for std_col, user_col in column_mapping.items():
                    if user_col != "不映射":
                        new_data[std_col] = data[user_col]
                    else:
                        # 对于未映射的列，填充默认值
                        if "日期" in std_col:
                            new_data[std_col] = pd.NaT
                        elif "金额" in std_col or "比例" in std_col:
                            new_data[std_col] = 0
                        else:
                            new_data[std_col] = ""
                
                # 添加其他必要的列与默认值
                if "定价状态" not in new_data.columns:
                    new_data["定价状态"] = "未开始"
                if "定价完成日期" not in new_data.columns:
                    new_data["定价完成日期"] = pd.NaT
                if "到货状态" not in new_data.columns:
                    new_data["到货状态"] = "未到货"
                if "到货日期" not in new_data.columns:
                    new_data["到货日期"] = pd.NaT
                if "到货比例" not in new_data.columns:
                    new_data["到货比例"] = 0
                if "发票状态" not in new_data.columns:
                    new_data["发票状态"] = "未开具"
                if "已开发票金额" not in new_data.columns:
                    new_data["已开发票金额"] = 0
                if "最近发票日期" not in new_data.columns:
                    new_data["最近发票日期"] = pd.NaT
                if "实际完成日期" not in new_data.columns:
                    new_data["实际完成日期"] = pd.NaT
                
                # 转换日期字段
                date_columns = ['创建日期', '预计完成日期', '实际完成日期', 
                               '定价完成日期', '到货日期', '最近发票日期']
                for col in date_columns:
                    if col in new_data.columns:
                        try:
                            new_data[col] = pd.to_datetime(new_data[col])
                        except:
                            new_data[col] = pd.NaT
                
                # 添加年份、季度和月份列
                if '创建日期' in new_data.columns:
                    new_data['年份'] = new_data['创建日期'].dt.year
                    new_data['季度'] = new_data['创建日期'].dt.quarter
                    new_data['月份'] = new_data['创建日期'].dt.month
                
                # 合并到现有数据或替换现有数据
                merge_option = st.radio(
                    "选择导入方式:",
                    ("合并到现有数据", "替换所有现有数据")
                )
                
                if merge_option == "合并到现有数据":
                    # 检查采购编号是否有重复
                    existing_codes = set(st.session_state.data['采购编号'])
                    new_codes = set(new_data['采购编号'])
                    duplicates = existing_codes.intersection(new_codes)
                    
                    if duplicates:
                        duplicate_handling = st.radio(
                            "发现重复的采购编号，如何处理?",
                            ("使用新数据更新", "保留原数据", "取消导入")
                        )
                        
                        if duplicate_handling == "使用新数据更新":
                            # 删除旧数据中的重复项
                            st.session_state.data = st.session_state.data[~st.session_state.data['采购编号'].isin(duplicates)]
                            # 合并数据
                            st.session_state.data = pd.concat([st.session_state.data, new_data], ignore_index=True)
                        elif duplicate_handling == "保留原数据":
                            # 从新数据中删除重复项
                            new_data = new_data[~new_data['采购编号'].isin(duplicates)]
                            # 合并数据
                            st.session_state.data = pd.concat([st.session_state.data, new_data], ignore_index=True)
                        else:  # 取消导入
                            st.warning("导入已取消")
                    else:
                        # 没有重复，直接合并
                        st.session_state.data = pd.concat([st.session_state.data, new_data], ignore_index=True)
                else:  # 替换所有现有数据
                    st.session_state.data = new_data
                
                # 保存数据
                try:
                    st.session_state.data.to_csv('data/procurement_data.csv', index=False)
                    st.success("数据已成功导入并保存!")
                except Exception as e:
                    st.error(f"保存数据失败: {e}")
        
        except Exception as e:
            st.error(f"读取文件失败: {e}")
    
    # 数据管理选项
    st.markdown('<div class="sub-header">数据管理</div>', unsafe_allow_html=True)
    
    # 显示当前数据预览
    with st.expander("查看当前数据"):
        st.write(st.session_state.data)
        
    # 数据下载
    st.markdown(
        get_download_link(st.session_state.data, 
                         "procurement_data.csv", 
                         "📥 下载数据为CSV文件"), 
        unsafe_allow_html=True
    )
    
    # 数据清除选项
    if st.button("清除所有数据"):
        confirm = st.checkbox("我确认要删除所有数据")
        if confirm:
            # 重置为空DataFrame
            st.session_state.data = pd.DataFrame(columns=st.session_state.data.columns)
            # 保存空数据
            st.session_state.data.to_csv('data/procurement_data.csv', index=False)
            st.success("所有数据已被清除")

elif menu == "进度统计分析":
    st.markdown('<div class="main-header">进度统计分析</div>', unsafe_allow_html=True)
    
    # 获取数据
    df = st.session_state.data
    
    # 过滤选项
    col1, col2, col3 = st.columns(3)
    
    with col1:
        year_filter = st.multiselect(
            "年份筛选:",
            options=sorted(df['年份'].dropna().unique()),
            default=sorted(df['年份'].dropna().unique())
        )
    
    with col2:
        quarter_filter = st.multiselect(
            "季度筛选:",
            options=sorted(df['季度'].dropna().unique()),
            default=sorted(df['季度'].dropna().unique())
        )
    
    with col3:
        department_filter = st.multiselect(
            "部门筛选:",
            options=sorted(df['采购部门'].dropna().unique()),
            default=sorted(df['采购部门'].dropna().unique())
        )
    
    # 应用过滤
    filtered_df = df[
        df['年份'].isin(year_filter) & 
        df['季度'].isin(quarter_filter) & 
        df['采购部门'].isin(department_filter)
    ]
    
    # 分析标签页
    tabs = st.tabs(["定价完成情况", "到货情况", "发票开具情况", "采购总体进度"])
    
    # 定价完成情况标签页
    with tabs[0]:
        st.markdown('<div class="sub-header">定价完成情况</div>', unsafe_allow_html=True)
        
        # 计算定价相关统计
        pricing_stats = filtered_df['定价状态'].value_counts().reset_index()
        pricing_stats.columns = ['定价状态', '数量']
        
        # 定价状态饼图
        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(pricing_stats, names='定价状态', values='数量',
                         color='定价状态',
                         color_discrete_map={
                             '未开始': '#FFB74D',
                             '进行中': '#64B5F6',
                             '已完成': '#81C784'
                         })
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # 定价完成率
            total_count = len(filtered_df)
            completed_count = len(filtered_df[filtered_df['定价状态'] == '已完成'])
            completion_rate = completed_count / total_count * 100 if total_count > 0 else 0
            
            st.markdown(f"""
            <div class="stat-card">
                <h3>定价完成情况统计</h3>
                <p>总采购需求数: <span class="highlight">{total_count}</span></p>
                <p>已完成定价数: <span class="highlight">{completed_count}</span></p>
                <p>定价完成率: <span class="highlight">{completion_rate:.2f}%</span></p>
            </div>
            """, unsafe_allow_html=True)
        
        # 按部门定价完成情况
        st.markdown('<div class="sub-header">按部门定价完成情况</div>', unsafe_allow_html=True)
        dept_pricing = filtered_df.groupby(['采购部门', '定价状态']).size().unstack(fill_value=0)
        
        if not dept_pricing.empty:
            # 计算完成率
            if '已完成' in dept_pricing.columns:
                dept_pricing['总数'] = dept_pricing.sum(axis=1)
                dept_pricing['完成率'] = dept_pricing['已完成'] / dept_pricing['总数'] * 100
                
                # 创建堆叠条形图
                dept_melted = dept_pricing.reset_index().melt(
                    id_vars=['采购部门', '总数', '完成率'],
                    value_vars=[c for c in dept_pricing.columns if c not in ['总数', '完成率']],
                    var_name='状态', value_name='数量'
                )
                
                fig = px.bar(
                    dept_melted,
                    x='采购部门',
                    y='数量',
                    color='状态',
                    barmode='stack',
                    text='数量',
                    color_discrete_map={
                        '未开始': '#FFB74D',
                        '进行中': '#64B5F6',
                        '已完成': '#81C784'
                    }
                )
                
                # 添加完成率线
                completion_data = dept_pricing.reset_index()
                fig.add_trace(go.Scatter(
                    x=completion_data['采购部门'],
                    y=completion_data['完成率'],
                    mode='lines+markers+text',
                    name='完成率 (%)',
                    yaxis='y2',
                    text=completion_data['完成率'].round(1).astype(str) + '%',
                    textposition='top center',
                    line=dict(color='red', width=2),
                    marker=dict(color='red', size=8)
                ))
                
                # 更新布局
                fig.update_layout(
                    height=500,
                    yaxis2=dict(
                        title='完成率 (%)',
                        overlaying='y',
                        side='right',
                        range=[0, 100]
                    ),
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=1.02,
                        xanchor="right",
                        x=1
                    )
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("没有已完成的定价数据")
        else:
            st.info("没有足够的数据进行部门定价分析")
    
    # 到货情况标签页
    with tabs[1]:
        st.markdown('<div class="sub-header">到货情况分析</div>', unsafe_allow_html=True)
        
        # 计算到货相关统计
        delivery_stats = filtered_df['到货状态'].value_counts().reset_index()
        delivery_stats.columns = ['到货状态', '数量']
        
        # 到货状态饼图
        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(delivery_stats, names='到货状态', values='数量',
                         color='到货状态',
                         color_discrete_map={
                             '未到货': '#E57373',
                             '部分到货': '#FFB74D',
                             '全部到货': '#81C784'
                         })
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # 到货完成率
            total_count = len(filtered_df)
            fully_delivered = len(filtered_df[filtered_df['到货状态'] == '全部到货'])
            partially_delivered = len(filtered_df[filtered_df['到货状态'] == '部分到货'])
            
            full_delivery_rate = fully_delivered / total_count * 100 if total_count > 0 else 0
            overall_delivery_rate = (fully_delivered + 
                                    filtered_df[filtered_df['到货状态'] == '部分到货']['到货比例'].sum() / 100) / total_count * 100 if total_count > 0 else 0
            
            st.markdown(f"""
            <div class="stat-card">
                <h3>到货情况统计</h3>
                <p>总采购需求数: <span class="highlight">{total_count}</span></p>
                <p>全部到货数: <span class="highlight">{fully_delivered}</span></p>
                <p>部分到货数: <span class="highlight">{partially_delivered}</span></p>
                <p>完全到货率: <span class="highlight">{full_delivery_rate:.2f}%</span></p>
                <p>总体到货进度: <span class="highlight">{overall_delivery_rate:.2f}%</span></p>
            </div>
            """, unsafe_allow_html=True)
        
        # 到货比例分布
        st.markdown('<div class="sub-header">到货比例分布</div>', unsafe_allow_html=True)
        
        # 创建到货比例的分布直方图
        delivery_pct = filtered_df[filtered_df['到货比例'] > 0]['到货比例']
        if not delivery_pct.empty:
            fig = px.histogram(
                delivery_pct,
                nbins=10,
                labels={'value': '到货比例', 'count': '数量'},
                title='到货比例分布',
                color_discrete_sequence=['#64B5F6']
            )
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("没有到货数据可供分析")
        
        # 按月到货趋势
        st.markdown('<div class="sub-header">按月到货趋势</div>', unsafe_allow_html=True)
        
        # 按月统计全部到货的数量
        monthly_delivery = filtered_df[filtered_df['到货日期'].notna()].copy()
        if not monthly_delivery.empty:
            # 添加到货月份列
            monthly_delivery['到货月份'] = monthly_delivery['到货日期'].dt.strftime('%Y-%m')
            
            # 按月份和到货状态统计
            monthly_delivery_stats = monthly_delivery.groupby(['到货月份', '到货状态']).size().unstack(fill_value=0)
            
            # 重新排序月份
            monthly_delivery_stats = monthly_delivery_stats.reset_index()
            monthly_delivery_stats['到货月份'] = pd.to_datetime(monthly_delivery_stats['到货月份'])
            monthly_delivery_stats = monthly_delivery_stats.sort_values('到货月份')
            monthly_delivery_stats['到货月份'] = monthly_delivery_stats['到货月份'].dt.strftime('%Y-%m')
            
            # 设置为索引以便绘图
            monthly_delivery_stats = monthly_delivery_stats.set_index('到货月份')
            
            # 创建堆叠条形图
            fig = px.bar(
                monthly_delivery_stats,
                barmode='stack',
                color_discrete_map={
                    '部分到货': '#FFB74D',
                    '全部到货': '#81C784'
                }
            )
            
            fig.update_layout(
                height=400,
                xaxis_title='月份',
                yaxis_title='数量',
                legend_title='到货状态'
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("没有到货日期数据可供分析")
    
    # 发票开具情况标签页
    with tabs[2]:
        st.markdown('<div class="sub-header">发票开具情况分析</div>', unsafe_allow_html=True)
        
        # 计算发票相关统计
        invoice_stats = filtered_df['发票状态'].value_counts().reset_index()
        invoice_stats.columns = ['发票状态', '数量']
        
        # 发票状态饼图
        col1, col2 = st.columns(2)
        with col1:
            fig = px.pie(invoice_stats, names='发票状态', values='数量',
                         color='发票状态',
                         color_discrete_map={
                             '未开具': '#E57373',
                             '部分开具': '#FFB74D',
                             '全部开具': '#81C784'
                         })
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # 发票开具率
            total_count = len(filtered_df)
            total_amount = filtered_df['采购金额'].sum()
            invoiced_amount = filtered_df['已开发票金额'].sum()
            
            fully_invoiced = len(filtered_df[filtered_df['发票状态'] == '全部开具'])
            partially_invoiced = len(filtered_df[filtered_df['发票状态'] == '部分开具'])
            
            full_invoice_rate = fully_invoiced / total_count * 100 if total_count > 0 else 0
            amount_invoice_rate = invoiced_amount / total_amount * 100 if total_amount > 0 else 0
            
            st.markdown(f"""
            <div class="stat-card">
                <h3>发票开具情况统计</h3>
                <p>总采购需求数: <span class="highlight">{total_count}</span></p>
                <p>全部开具数: <span class="highlight">{fully_invoiced}</span></p>
                <p>部分开具数: <span class="highlight">{partially_invoiced}</span></p>
                <p>完全开具率: <span class="highlight">{full_invoice_rate:.2f}%</span></p>
                <p>总采购金额: <span class="highlight">{total_amount:,.2f}</span></p>
                <p>已开发票金额: <span class="highlight">{invoiced_amount:,.2f}</span></p>
                <p>金额开票率: <span class="highlight">{amount_invoice_rate:.2f}%</span></p>
            </div>
            """, unsafe_allow_html=True)
        
        # 按部门发票开具情况
        st.markdown('<div class="sub-header">按部门发票开具情况</div>', unsafe_allow_html=True)
        
        # 按部门统计发票金额和总金额
        dept_invoice = filtered_df.groupby('采购部门').agg({
            '采购金额': 'sum',
            '已开发票金额': 'sum'
        }).reset_index()
        
        # 计算开票率
        dept_invoice['开票率'] = dept_invoice['已开发票金额'] / dept_invoice['采购金额'] * 100
        
        # 创建图表
        fig = go.Figure()
        
        # 添加金额条形图
        fig.add_trace(go.Bar(
            x=dept_invoice['采购部门'],
            y=dept_invoice['采购金额'],
            name='采购金额',
            marker_color='#64B5F6'
        ))
        
        fig.add_trace(go.Bar(
            x=dept_invoice['采购部门'],
            y=dept_invoice['已开发票金额'],
            name='已开发票金额',
            marker_color='#81C784'
        ))
        
        # 添加开票率线
        fig.add_trace(go.Scatter(
            x=dept_invoice['采购部门'],
            y=dept_invoice['开票率'],
            mode='lines+markers+text',
            name='开票率 (%)',
            yaxis='y2',
            text=dept_invoice['开票率'].round(1).astype(str) + '%',
            textposition='top center',
            line=dict(color='red', width=2),
            marker=dict(color='red', size=8)
        ))
        
        # 更新布局
        fig.update_layout(
            height=500,
            barmode='group',
            yaxis=dict(
                title='金额'
            ),
            yaxis2=dict(
                title='开票率 (%)',
                overlaying='y',
                side='right',
                range=[0, 100]
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    # 采购总体进度标签页
    with tabs[3]:
        st.markdown('<div class="sub-header">采购总体进度分析</div>', unsafe_allow_html=True)
        
        # 计算各阶段完成率
        total_count = len(filtered_df)
        
        # 定价完成率
        pricing_completed = len(filtered_df[filtered_df['定价状态'] == '已完成'])
        pricing_rate = pricing_completed / total_count * 100 if total_count > 0 else 0
        
        # 到货完成率
        delivery_completed = len(filtered_df[filtered_df['到货状态'] == '全部到货'])
        delivery_rate = delivery_completed / total_count * 100 if total_count > 0 else 0
        
        # 发票完成率
        invoice_completed = len(filtered_df[filtered_df['发票状态'] == '全部开具'])
        invoice_rate = invoice_completed / total_count * 100 if total_count > 0 else 0
        
        # 整体完成率
        overall_completed = len(filtered_df[filtered_df['采购状态'] == '已完成'])
        overall_rate = overall_completed / total_count * 100 if total_count > 0 else 0
        
        # 显示进度卡片
        st.markdown(f"""
        <div class="stat-card">
            <h3>采购流程各阶段完成率</h3>
            <p>总采购需求数: <span class="highlight">{total_count}</span></p>
            <p>定价阶段完成率: <span class="highlight">{pricing_rate:.2f}%</span></p>
            <p>到货阶段完成率: <span class="highlight">{delivery_rate:.2f}%</span></p>
            <p>发票开具完成率: <span class="highlight">{invoice_rate:.2f}%</span></p>
            <p>整体完成率: <span class="highlight">{overall_rate:.2f}%</span></p>
        </div>
        """, unsafe_allow_html=True)
        
        # 创建进度对比图表
        stages = ['定价阶段', '到货阶段', '发票开具', '整体完成']
        rates = [pricing_rate, delivery_rate, invoice_rate, overall_rate]
        
        fig = px.bar(
            x=stages,
            y=rates,
            labels={'x': '采购阶段', 'y': '完成率 (%)'},
            color=rates,
            color_continuous_scale='blues',
            text=[f"{rate:.1f}%" for rate in rates]
        )
        
        fig.update_layout(
            height=400,
            yaxis=dict(range=[0, 100])
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # 按月完成情况趋势
        st.markdown('<div class="sub-header">按月完成情况趋势</div>', unsafe_allow_html=True)
        
        # 按月统计各阶段完成情况
        filtered_df['月份标签'] = pd.to_datetime(filtered_df['创建日期']).dt.strftime('%Y-%m')
        
        monthly_stats = filtered_df.groupby('月份标签').agg(
            总数=('采购编号', 'count'),
            定价完成=('定价状态', lambda x: (x == '已完成').sum()),
            到货完成=('到货状态', lambda x: (x == '全部到货').sum()),
            发票完成=('发票状态', lambda x: (x == '全部开具').sum()),
            整体完成=('采购状态', lambda x: (x == '已完成').sum())
        ).reset_index()
        
        # 计算完成率
        for col in ['定价完成', '到货完成', '发票完成', '整体完成']:
            monthly_stats[f'{col}率'] = monthly_stats[col] / monthly_stats['总数'] * 100
        
        # 按时间排序
        monthly_stats['排序日期'] = pd.to_datetime(monthly_stats['月份标签'])
        monthly_stats = monthly_stats.sort_values('排序日期')
        
        # 创建折线图
        fig = go.Figure()
        
        for col, name, color in [
            ('定价完成率', '定价阶段', '#1976D2'),
            ('到货完成率', '到货阶段', '#388E3C'),
            ('发票完成率', '发票开具', '#F57C00'),
            ('整体完成率', '整体完成', '#D32F2F')
        ]:
            fig.add_trace(go.Scatter(
                x=monthly_stats['月份标签'],
                y=monthly_stats[col],
                mode='lines+markers',
                name=name,
                line=dict(width=3, color=color),
                marker=dict(size=8, color=color)
            ))
        
        fig.update_layout(
            height=500,
            xaxis_title='月份',
            yaxis_title='完成率 (%)',
            yaxis=dict(range=[0, 100]),
            legend_title='采购阶段',
            hovermode="x unified"
        )
        
        st.plotly_chart(fig, use_container_width=True)

elif menu == "供应商管理":
    st.markdown('<div class="main-header">供应商管理与分析</div>', unsafe_allow_html=True)
    
    # 获取数据
    df = st.session_state.data
    
    # 提取供应商数据
    suppliers = df['供应商名称'].unique()
    num_suppliers = len(suppliers)
    
    # 创建按季度的新供应商统计
    df['季度标识'] = df['年份'].astype(str) + '-Q' + df['季度'].astype(str)
    
    # 按季度统计首次出现的供应商
    supplier_first_appearance = df.groupby('供应商名称')['创建日期'].min().reset_index()
    supplier_first_appearance['年份'] = pd.to_datetime(supplier_first_appearance['创建日期']).dt.year
    supplier_first_appearance['季度'] = pd.to_datetime(supplier_first_appearance['创建日期']).dt.quarter
    supplier_first_appearance['季度标识'] = supplier_first_appearance['年份'].astype(str) + '-Q' + supplier_first_appearance['季度'].astype(str)
    
    # 按季度统计新增供应商数量
    new_suppliers_by_quarter = supplier_first_appearance.groupby('季度标识').size().reset_index(name='新增供应商数')
    
    # 确保季度标识按时间顺序排序
    new_suppliers_by_quarter['排序'] = pd.to_datetime(new_suppliers_by_quarter['季度标识'].str.replace('Q', '-'))
    new_suppliers_by_quarter = new_suppliers_by_quarter.sort_values('排序')
    new_suppliers_by_quarter = new_suppliers_by_quarter.drop(columns=['排序'])
    
    # 计算每个季度的累计供应商数量
    if not new_suppliers_by_quarter.empty:
        new_suppliers_by_quarter['累计供应商数'] = new_suppliers_by_quarter['新增供应商数'].cumsum()
    else:
        new_suppliers_by_quarter['累计供应商数'] = 0
    
    # 显示供应商基本统计信息
    st.markdown('<div class="sub-header">供应商基本统计</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{num_suppliers}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">总供应商数量</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col2:
        # 计算最近一个季度的新增供应商
        if not new_suppliers_by_quarter.empty:
            latest_quarter_new = new_suppliers_by_quarter.iloc[-1]['新增供应商数']
        else:
            latest_quarter_new = 0
            
        st.markdown('<div class="stat-card">', unsafe_allow_html=True)
        st.markdown(f'<div class="stat-value">{latest_quarter_new}</div>', unsafe_allow_html=True)
        st.markdown('<div class="stat-label">最近季度新增供应商</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
    with col3:
        # 计算最活跃的供应商
        supplier_activity = df.groupby('供应商名称').size().reset_index(name='采购次数')
        most_active_supplier = supplier_activity.sort_values('采购次数', ascending=False).iloc[0] if not supplier_activity.empty else None
        
        if most_active_supplier is not None:
            st.markdown('<div class="stat-card">', unsafe_allow_html=True)
            st.markdown(f'<div class="stat-value">{most_active_supplier["供应商名称"]}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="stat-label">最活跃供应商 ({most_active_supplier["采购次数"]}次)</div>', unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="stat-card">', unsafe_allow_html=True)
            st.markdown('<div class="stat-value">无数据</div>', unsafe_allow_html=True)
            st.markdown('<div class="stat-label">最活跃供应商</div>', unsafe_allow_html=True)
            st.markdown('</div>', unsafe_allow_html=True)
    
    # 新增供应商趋势
    st.markdown('<div class="sub-header">新增供应商趋势</div>', unsafe_allow_html=True)
    
    if not new_suppliers_by_quarter.empty:
        # 创建组合图表
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        
        # 添加柱状图 - 新增供应商数
        fig.add_trace(
            go.Bar(
                x=new_suppliers_by_quarter['季度标识'],
                y=new_suppliers_by_quarter['新增供应商数'],
                name="季度新增供应商数",
                marker_color='#64B5F6'
            ),
            secondary_y=False
        )
        
        # 添加折线图 - 累计供应商数
        fig.add_trace(
            go.Scatter(
                x=new_suppliers_by_quarter['季度标识'],
                y=new_suppliers_by_quarter['累计供应商数'],
                name="累计供应商数",
                mode='lines+markers',
                line=dict(color='#FF7043', width=3),
                marker=dict(size=8)
            ),
            secondary_y=True
        )
        
        # 更新轴标签
        fig.update_layout(
            title_text="季度新增与累计供应商数量趋势",
            height=500,
            xaxis_title="季度",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        fig.update_yaxes(title_text="新增供应商数", secondary_y=False)
        fig.update_yaxes(title_text="累计供应商数", secondary_y=True)
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("没有足够的数据来分析供应商趋势")
    
    # 供应商采购金额分析
    st.markdown('<div class="sub-header">供应商采购金额分析</div>', unsafe_allow_html=True)
    
    # 计算每个供应商的采购总额
    supplier_amounts = df.groupby('供应商名称')['采购金额'].sum().reset_index()
    supplier_amounts = supplier_amounts.sort_values('采购金额', ascending=False)
    
    # 取前10名供应商
    top_suppliers = supplier_amounts.head(10)
    
    if not top_suppliers.empty:
        fig = px.bar(
            top_suppliers,
            x='供应商名称',
            y='采购金额',
            labels={'供应商名称': '供应商', '采购金额': '采购总金额'},
            color='采购金额',
            color_continuous_scale='blues',
            text_auto='.2s'
        )
        
        fig.update_layout(
            height=500,
            xaxis_title="供应商",
            yaxis_title="采购总金额",
            xaxis={'categoryorder':'total descending'}
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("没有足够的数据来分析供应商采购金额")
    
    # 供应商绩效分析
    st.markdown('<div class="sub-header">供应商绩效分析</div>', unsafe_allow_html=True)
    
    # 按供应商统计平均交付时间(从定价完成到到货的天数)
    supplier_performance = []
    
    for supplier in df['供应商名称'].unique():
        supplier_df = df[df['供应商名称'] == supplier]
        
        # 只考虑有定价完成日期和到货日期的记录
        delivery_records = supplier_df[supplier_df['定价完成日期'].notna() & supplier_df['到货日期'].notna()]
        
        if len(delivery_records) > 0:
            # 计算交付时间(天)
            delivery_records['交付时间'] = (delivery_records['到货日期'] - delivery_records['定价完成日期']).dt.days
            
            # 计算平均交付时间
            avg_delivery_time = delivery_records['交付时间'].mean()
            
            # 计算准时率(假设预期交付时间为45天)
            expected_time = 45
            on_time_delivery = (delivery_records['交付时间'] <= expected_time).sum() / len(delivery_records) * 100
            
            # 计算采购总额
            total_amount = supplier_df['采购金额'].sum()
            
            # 计算交易次数
            transaction_count = len(supplier_df)
            
            supplier_performance.append({
                '供应商名称': supplier,
                '平均交付时间(天)': avg_delivery_time,
                '准时交付率(%)': on_time_delivery,
                '采购总额': total_amount,
                '交易次数': transaction_count
            })
    
    if supplier_performance:
        # 创建DataFrame
        performance_df = pd.DataFrame(supplier_performance)
        
        # 根据交易次数筛选有足够数据的供应商
        min_transactions = 2  # 至少2次交易的供应商
        filtered_performance = performance_df[performance_df['交易次数'] >= min_transactions]
        
        if not filtered_performance.empty:
            # 添加评级计算
            filtered_performance['评级'] = 'C'
            filtered_performance.loc[(filtered_performance['准时交付率(%)'] >= 80) &
                                  (filtered_performance['平均交付时间(天)'] <= 40), '评级'] = 'A'
            filtered_performance.loc[(filtered_performance['准时交付率(%)'] >= 60) &
                                  (filtered_performance['准时交付率(%)'] < 80) &
                                  (filtered_performance['平均交付时间(天)'] <= 50), '评级'] = 'B'
            filtered_performance.loc[(filtered_performance['准时交付率(%)'] < 60) |
                                  (filtered_performance['平均交付时间(天)'] > 60), '评级'] = 'D'
            
            # 创建供应商绩效表格
            st.dataframe(
                filtered_performance.sort_values('评级').style.format({
                    '平均交付时间(天)': '{:.1f}',
                    '准时交付率(%)': '{:.1f}',
                    '采购总额': '{:,.0f}',
                    '交易次数': '{:0.0f}'
                }).applymap(
                    lambda x: 'background-color: #81C784' if x == 'A' else
                    'background-color: #64B5F6' if x == 'B' else
                    'background-color: #FFB74D' if x == 'C' else
                    'background-color: #E57373' if x == 'D' else '',
                    subset=['评级']
                )
            )
            
            # 创建散点图
            fig = px.scatter(
                filtered_performance,
                x='平均交付时间(天)',
                y='准时交付率(%)',
                size='采购总额',
                color='评级',
                hover_name='供应商名称',
                size_max=50,
                color_discrete_map={
                    'A': '#81C784',
                    'B': '#64B5F6',
                    'C': '#FFB74D',
                    'D': '#E57373'
                }
            )
            
            fig.update_layout(
                height=500,
                xaxis_title='平均交付时间(天)',
                yaxis_title='准时交付率(%)',
                xaxis=dict(range=[0, max(filtered_performance['平均交付时间(天)']) * 1.1]),
                yaxis=dict(range=[0, 100])
            )
            
            # 添加评级区域背景
            fig.add_shape(
                type="rect", x0=0, x1=40, y0=80, y1=100,
                fillcolor="rgba(129, 199, 132, 0.2)", layer="below", line_width=0
            )
            
            fig.add_shape(
                type="rect", x0=0, x1=50, y0=60, y1=80,
                fillcolor="rgba(100, 181, 246, 0.2)", layer="below", line_width=0
            )
            
            fig.add_shape(
                type="rect", x0=40, x1=60, y0=20, y1=60,
                fillcolor="rgba(255, 183, 77, 0.2)", layer="below", line_width=0
            )
            
            fig.add_shape(
                type="rect", x0=50, x1=max(filtered_performance['平均交付时间(天)']) * 1.1, y0=0, y1=60,
                fillcolor="rgba(229, 115, 115, 0.2)", layer="below", line_width=0
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
        else:
            st.info("没有足够的供应商交易记录数据，无法进行绩效分析")
    else:
        st.info("没有足够的供应商交付数据，无法进行绩效分析")

elif menu == "月度采购统计":
    st.markdown('<div class="main-header">月度采购统计</div>', unsafe_allow_html=True)
    
    # 获取数据
    df = st.session_state.data
    
    # 过滤选项
    col1, col2 = st.columns(2)
    
    with col1:
        year_filter = st.multiselect(
            "年份筛选:",
            options=sorted(df['年份'].dropna().unique()),
            default=sorted(df['年份'].dropna().unique())
        )
    
    with col2:
        department_filter = st.multiselect(
            "部门筛选:",
            options=sorted(df['采购部门'].dropna().unique()),
            default=sorted(df['采购部门'].dropna().unique())
        )
    
    # 应用过滤
    filtered_df = df[
        df['年份'].isin(year_filter) &
        df['采购部门'].isin(department_filter)
    ]
    
    # 确保有日期数据
    if len(filtered_df) > 0:
        # 添加月份标签
        filtered_df['月份标签'] = pd.to_datetime(filtered_df['创建日期']).dt.strftime('%Y-%m')
        
        # 按月统计采购任务数量和金额
        monthly_stats = filtered_df.groupby('月份标签').agg(
            采购需求数=('采购编号', 'count'),
            已完成采购数=('采购状态', lambda x: (x == '已完成').sum()),
            采购总金额=('采购金额', 'sum'),
            已完成金额=('采购金额', lambda x: filtered_df.loc[filtered_df['采购状态'] == '已完成', '采购金额'].sum())
        ).reset_index()
        
        # 计算完成率
        monthly_stats['完成率'] = monthly_stats['已完成采购数'] / monthly_stats['采购需求数'] * 100
        monthly_stats['金额完成率'] = monthly_stats['已完成金额'] / monthly_stats['采购总金额'] * 100
        
        # 按时间排序
        monthly_stats['排序日期'] = pd.to_datetime(monthly_stats['月份标签'])
        monthly_stats = monthly_stats.sort_values('排序日期')
        
        # 月度总览
        st.markdown('<div class="sub-header">月度采购总览</div>', unsafe_allow_html=True)
        
        # 显示月度统计表格
        st.dataframe(
            monthly_stats[['月份标签', '采购需求数', '已完成采购数', '完成率', '采购总金额', '已完成金额', '金额完成率']].style.format({
                '完成率': '{:.1f}%',
                '金额完成率': '{:.1f}%',
                '采购总金额': '{:,.0f}',
                '已完成金额': '{:,.0f}'
            })
        )
        
        # 创建月度采购数量趋势图
        st.markdown('<div class="sub-header">月度采购数量趋势</div>', unsafe_allow_html=True)
        
        # 绘制趋势图
        fig = go.Figure()
        
        # 添加采购需求数柱状图
        fig.add_trace(go.Bar(
            x=monthly_stats['月份标签'],
            y=monthly_stats['采购需求数'],
            name='采购需求数',
            marker_color='#64B5F6'
        ))
        
        # 添加已完成采购数柱状图
        fig.add_trace(go.Bar(
            x=monthly_stats['月份标签'],
            y=monthly_stats['已完成采购数'],
            name='已完成采购数',
            marker_color='#81C784'
        ))
        
        # 添加完成率线
        fig.add_trace(go.Scatter(
            x=monthly_stats['月份标签'],
            y=monthly_stats['完成率'],
            mode='lines+markers',
            name='完成率 (%)',
            yaxis='y2',
            line=dict(color='#FF7043', width=3),
            marker=dict(size=8)
        ))
        
        # 更新布局
        fig.update_layout(
            height=500,
            barmode='group',
            xaxis_title='月份',
            yaxis=dict(
                title='采购数量'
            ),
            yaxis2=dict(
                title='完成率 (%)',
                overlaying='y',
                side='right',
                range=[0, 100]
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # 月度金额趋势
        st.markdown('<div class="sub-header">月度采购金额趋势</div>', unsafe_allow_html=True)
        
        # 创建月度金额趋势图
        fig = go.Figure()
        
        # 添加采购总金额柱状图
        fig.add_trace(go.Bar(
            x=monthly_stats['月份标签'],
            y=monthly_stats['采购总金额'],
            name='采购总金额',
            marker_color='#64B5F6'
        ))
        
        # 添加已完成金额柱状图
        fig.add_trace(go.Bar(
            x=monthly_stats['月份标签'],
            y=monthly_stats['已完成金额'],
            name='已完成金额',
            marker_color='#81C784'
        ))
        
        # 添加金额完成率线
        fig.add_trace(go.Scatter(
            x=monthly_stats['月份标签'],
            y=monthly_stats['金额完成率'],
            mode='lines+markers',
            name='金额完成率 (%)',
            yaxis='y2',
            line=dict(color='#FF7043', width=3),
            marker=dict(size=8)
        ))
        
        # 更新布局
        fig.update_layout(
            height=500,
            barmode='group',
            xaxis_title='月份',
            yaxis=dict(
                title='金额'
            ),
            yaxis2=dict(
                title='金额完成率 (%)',
                overlaying='y',
                side='right',
                range=[0, 100]
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # 部门月度对比分析
        st.markdown('<div class="sub-header">部门月度采购对比</div>', unsafe_allow_html=True)
        
        # 按部门和月份分组统计
        dept_monthly = filtered_df.groupby(['采购部门', '月份标签']).agg(
            采购需求数=('采购编号', 'count'),
            已完成采购数=('采购状态', lambda x: (x == '已完成').sum()),
            采购总金额=('采购金额', 'sum')
        ).reset_index()
        
        # 部分完成率
        dept_monthly['完成率'] = dept_monthly['已完成采购数'] / dept_monthly['采购需求数'] * 100
        
        # 选择月份进行部门对比
        selected_month = st.selectbox(
            "选择月份进行部门对比:",
            options=sorted(dept_monthly['月份标签'].unique(), reverse=True)
        )
        
        # 筛选选定月份的数据
        selected_month_data = dept_monthly[dept_monthly['月份标签'] == selected_month]
        
        if not selected_month_data.empty:
            # 排序
            selected_month_data = selected_month_data.sort_values('采购需求数', ascending=False)
            
            # 创建部门对比图
            fig = go.Figure()
            
            # 添加采购需求数柱状图
            fig.add_trace(go.Bar(
                x=selected_month_data['采购部门'],
                y=selected_month_data['采购需求数'],
                name='采购需求数',
                marker_color='#64B5F6'
            ))
            
            # 添加已完成采购数柱状图
            fig.add_trace(go.Bar(
                x=selected_month_data['采购部门'],
                y=selected_month_data['已完成采购数'],
                name='已完成采购数',
                marker_color='#81C784'
            ))
            
            # 添加完成率线
            fig.add_trace(go.Scatter(
                x=selected_month_data['采购部门'],
                y=selected_month_data['完成率'],
                mode='lines+markers+text',
                name='完成率 (%)',
                yaxis='y2',
                text=selected_month_data['完成率'].round(1).astype(str) + '%',
                textposition='top center',
                line=dict(color='#FF7043', width=3),
                marker=dict(size=8)
            ))
            
            # 更新布局
            fig.update_layout(
                height=500,
                title=f'{selected_month} 各部门采购对比',
                barmode='group',
                xaxis_title='部门',
                yaxis=dict(
                    title='采购数量'
                ),
                yaxis2=dict(
                    title='完成率 (%)',
                    overlaying='y',
                    side='right',
                    range=[0, 100]
                ),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1
                )
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # 添加部门采购金额对比图
            fig = px.bar(
                selected_month_data,
                x='采购部门',
                y='采购总金额',
                color='采购部门',
                labels={'采购部门': '部门', '采购总金额': '采购金额'},
                title=f'{selected_month} 各部门采购金额对比'
            )
            
            fig.update_layout(
                height=450,
                xaxis={'categoryorder':'total descending'}
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info(f"选定月份 {selected_month} 没有数据")
    else:
        st.info("没有足够的数据进行月度统计分析")

elif menu == "查询与导出":
    st.markdown('<div class="main-header">数据查询与导出</div>', unsafe_allow_html=True)
    
    # 获取数据
    df = st.session_state.data
    
    # 高级查询选项
    st.markdown('<div class="sub-header">高级查询</div>', unsafe_allow_html=True)
    
    # 创建多维度筛选选项
    col1, col2 = st.columns(2)
    
    with col1:
        # 时间范围筛选
        st.markdown("**时间范围筛选**", unsafe_allow_html=True)
        
        date_filter_type = st.radio(
            "选择时间筛选方式:",
            options=["按年份和季度", "按日期范围"]
        )
        
        if date_filter_type == "按年份和季度":
            year_filter = st.multiselect(
                "年份:",
                options=sorted(df['年份'].dropna().unique()),
                default=sorted(df['年份'].dropna().unique())
            )
            
            quarter_filter = st.multiselect(
                "季度:",
                options=sorted(df['季度'].dropna().unique()),
                default=sorted(df['季度'].dropna().unique())
            )
            
            # 应用年份和季度筛选
            filtered_df = df[
                df['年份'].isin(year_filter) &
                df['季度'].isin(quarter_filter)
            ]
            
        else:  # 按日期范围
            date_col = st.selectbox(
                "选择日期字段:",
                options=['创建日期', '预计完成日期', '实际完成日期', '定价完成日期', '到货日期', '最近发票日期']
            )
            
            # 获取选定日期列的最小和最大日期
            min_date = df[date_col].dropna().min()
            max_date = df[date_col].dropna().max()
            
            if pd.notna(min_date) and pd.notna(max_date):
                date_range = st.date_input(
                    "选择日期范围:",
                    value=(min_date.date(), max_date.date())
                )
                
                if len(date_range) == 2:
                    start_date, end_date = date_range
                    # 转换为datetime
                    start_date = pd.Timestamp(start_date)
                    end_date = pd.Timestamp(end_date)
                    
                    # 应用日期范围筛选
                    filtered_df = df[
                        (df[date_col] >= start_date) &
                        (df[date_col] <= end_date)
                    ]
                else:
                    filtered_df = df  # 如果没有选择范围，使用全部数据
            else:
                st.warning(f"选定的日期字段 {date_col} 没有有效的日期数据")
                filtered_df = df
        
    with col2:
        # 状态和其他筛选
        st.markdown("**状态筛选**", unsafe_allow_html=True)
        
        # 采购状态筛选
        procurement_status_filter = st.multiselect(
            "采购状态:",
            options=sorted(df['采购状态'].unique()),
            default=sorted(df['采购状态'].unique())
        )
        
        # 定价状态筛选
        pricing_status_filter = st.multiselect(
            "定价状态:",
            options=sorted(df['定价状态'].unique()),
            default=sorted(df['定价状态'].unique())
        )
        
        # 到货状态筛选
        delivery_status_filter = st.multiselect(
            "到货状态:",
            options=sorted(df['到货状态'].unique()),
            default=sorted(df['到货状态'].unique())
        )
        
        # 发票状态筛选
        invoice_status_filter = st.multiselect(
            "发票状态:",
            options=sorted(df['发票状态'].unique()),
            default=sorted(df['发票状态'].unique())
        )
        
        # 应用状态筛选
        filtered_df = filtered_df[
            filtered_df['采购状态'].isin(procurement_status_filter) &
            filtered_df['定价状态'].isin(pricing_status_filter) &
            filtered_df['到货状态'].isin(delivery_status_filter) &
            filtered_df['发票状态'].isin(invoice_status_filter)
        ]
    
    # 部门和供应商筛选
    col1, col2 = st.columns(2)
    
    with col1:
        # 部门筛选
        department_filter = st.multiselect(
            "部门:",
            options=sorted(df['采购部门'].unique()),
            default=[]
        )
        
        if department_filter:
            filtered_df = filtered_df[filtered_df['采购部门'].isin(department_filter)]
    
    with col2:
        # 供应商筛选
        supplier_filter = st.multiselect(
            "供应商:",
            options=sorted(df['供应商名称'].unique()),
            default=[]
        )
        
        if supplier_filter:
            filtered_df = filtered_df[filtered_df['供应商名称'].isin(supplier_filter)]
    
    # 金额范围筛选
    st.markdown("**金额范围筛选**", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    
    with col1:
        min_amount = st.number_input(
            "最小金额:",
            min_value=0,
            value=int(df['采购金额'].min()) if len(df) > 0 else 0
        )
    
    with col2:
        max_amount = st.number_input(
            "最大金额:",
            min_value=0,
            value=int(df['采购金额'].max()) if len(df) > 0 else 1000000
        )
    
    # 应用金额筛选
    filtered_df = filtered_df[
        (filtered_df['采购金额'] >= min_amount) &
        (filtered_df['采购金额'] <= max_amount)
    ]
    
    # 关键词搜索
    search_keyword = st.text_input("关键词搜索 (项目名称或采购编号):")
    
    if search_keyword:
        # 在项目名称和采购编号中搜索关键词
        filtered_df = filtered_df[
            filtered_df['项目名称'].str.contains(search_keyword, case=False, na=False) |
            filtered_df['采购编号'].str.contains(search_keyword, case=False, na=False)
        ]
    
    # 显示查询结果
    st.markdown('<div class="sub-header">查询结果</div>', unsafe_allow_html=True)
    
    if len(filtered_df) > 0:
        st.write(f"共找到 {len(filtered_df)} 条记录")
        
        # 选择要展示的列
        all_columns = filtered_df.columns.tolist()
        default_columns = ['采购编号', '项目名称', '创建日期', '采购状态', '采购金额',
                          '供应商名称', '采购部门', '定价状态', '到货状态', '发票状态']
        
        selected_columns = st.multiselect(
            "选择要显示的列:",
            options=all_columns,
            default=[col for col in default_columns if col in all_columns]
        )
        
        if selected_columns:
            # 显示筛选后的数据
            st.dataframe(filtered_df[selected_columns])
        else:
            st.dataframe(filtered_df)
            
        # 导出功能
        st.markdown('<div class="sub-header">数据导出</div>', unsafe_allow_html=True)
        
        export_format = st.radio(
            "选择导出格式:",
            options=["CSV", "Excel"]
        )
        
        if export_format == "CSV":
            # 提供CSV下载链接
            st.markdown(
                get_download_link(
                    filtered_df,
                    "procurement_export.csv",
                    "📥 下载为CSV文件"
                ),
                unsafe_allow_html=True
            )
        else:
            # 提供Excel下载
            # 由于streamlit限制，我们不能直接提供Excel下载
            # 我们可以使用一个临时的CSV导出，并提示用户在Excel中打开
            st.markdown(
                get_download_link(
                    filtered_df,
                    "procurement_export.csv",
                    "📥 下载为CSV文件 (可在Excel中打开)"
                ),
                unsafe_allow_html=True
            )
            st.info("注意：下载的CSV文件可以在Excel中打开并另存为Excel格式。")
        
        # 统计摘要
        if st.checkbox("显示统计摘要"):
            st.markdown('<div class="sub-header">查询结果统计摘要</div>', unsafe_allow_html=True)
            
            # 基本统计信息
            total_records = len(filtered_df)
            total_amount = filtered_df['采购金额'].sum()
            avg_amount = filtered_df['采购金额'].mean()
            
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("总记录数", f"{total_records}")
                
            with col2:
                st.metric("总金额", f"{total_amount:,.0f}")
                
            with col3:
                st.metric("平均金额", f"{avg_amount:,.0f}")
            
            # 采购状态分布
            status_counts = filtered_df['采购状态'].value_counts()
            
            fig = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                title="采购状态分布",
                color=status_counts.index,
                color_discrete_map={
                    '未开始': '#FFB74D',
                    '进行中': '#64B5F6',
                    '已完成': '#81C784',
                    '已取消': '#E57373'
                }
            )
            
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("没有找到符合条件的记录")