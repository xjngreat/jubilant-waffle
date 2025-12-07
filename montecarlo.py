import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import warnings
warnings.filterwarnings('ignore')

# 设置页面配置
st.set_page_config(
    page_title="蒙特卡洛投资组合优化器",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 应用标题
st.title("📈 蒙特卡洛投资组合优化器")
st.markdown("---")

# 初始化session state
if 'scenarios' not in st.session_state:
    st.session_state.scenarios = [{
        'scenario': '',
        'probability': '',
        'return_rate': '',
        'remark': ''
    }]

if 'results' not in st.session_state:
    st.session_state.results = None

# 侧边栏 - 操作面板
with st.sidebar:
    st.header("⚙️ 操作面板")
    
    # 添加情景按钮
    if st.button("➕ 添加情景", use_container_width=True):
        st.session_state.scenarios.append({
            'scenario': '',
            'probability': '',
            'return_rate': '',
            'remark': ''
        })
        st.rerun()
    
    # 删除最后一行按钮
    if st.button("➖ 删除最后一行", use_container_width=True):
        if len(st.session_state.scenarios) > 1:
            st.session_state.scenarios.pop()
            st.rerun()
    
    st.markdown("---")
    
    # 调整概率按钮
    if st.button("🔢 调整概率总和为100%", use_container_width=True):
        # 获取数据
        data = []
        total_prob = 0
        
        for i, scenario in enumerate(st.session_state.scenarios):
            prob_str = scenario['probability']
            if prob_str:
                try:
                    prob = float(prob_str)
                    if prob >= 0:
                        total_prob += prob
                        data.append(prob)
                    else:
                        st.error(f"第 {i+1} 行概率不能为负数！")
                        break
                except ValueError:
                    st.error(f"第 {i+1} 行概率格式错误！")
                    break
        
        if total_prob > 0 and len(data) == len(st.session_state.scenarios):
            adjustment_factor = 100.0 / total_prob
            
            # 更新概率
            for i, scenario in enumerate(st.session_state.scenarios):
                if scenario['probability']:
                    original_prob = float(scenario['probability'])
                    adjusted_prob = original_prob * adjustment_factor
                    st.session_state.scenarios[i]['probability'] = f"{adjusted_prob:.4f}"
            
            st.success(f"概率已调整！原总概率: {total_prob:.4f}%，新总概率: 100%")
            st.rerun()
    
    # 运行模拟按钮
    if st.button("🚀 运行蒙特卡洛模拟", type="primary", use_container_width=True):
        # 验证并获取数据
        valid = True
        scenarios_data = []
        total_prob = 0
        
        for i, scenario in enumerate(st.session_state.scenarios):
            # 检查必填字段
            if not scenario['scenario'].strip():
                st.error(f"第 {i+1} 行情景不能为空！")
                valid = False
                break
            
            if not scenario['probability'].strip():
                st.error(f"第 {i+1} 行概率不能为空！")
                valid = False
                break
            
            if not scenario['return_rate'].strip():
                st.error(f"第 {i+1} 行回报率不能为空！")
                valid = False
                break
            
            try:
                prob = float(scenario['probability'])
                return_rate = float(scenario['return_rate'])
                
                if prob < 0:
                    st.error(f"第 {i+1} 行概率不能为负数！")
                    valid = False
                    break
                
                total_prob += prob
                
                scenarios_data.append({
                    'scenario': scenario['scenario'],
                    'probability': prob,
                    'return_rate': return_rate,
                    'remark': scenario['remark']
                })
                
            except ValueError:
                st.error(f"第 {i+1} 行概率或回报率格式错误！")
                valid = False
                break
        
        if valid and len(scenarios_data) >= 2:
            # 检查概率总和
            if abs(total_prob - 100.0) > 0.0001:
                st.warning(f"概率总和为 {total_prob:.2f}%，不是100%。")
                
                # 自动调整
                adjustment_factor = 100.0 / total_prob
                for i in range(len(scenarios_data)):
                    scenarios_data[i]['probability'] *= adjustment_factor
                total_prob = 100.0
                st.info(f"已自动调整为100%")
            
            # 检查负回报率
            negative_returns = [item['return_rate'] for item in scenarios_data if item['return_rate'] < 0]
            if not negative_returns:
                st.warning("所有回报率都是非负数。公式需要至少一个负回报率来计算。")
                min_negative_return = 0
            else:
                min_negative_return = min(negative_returns)
            
            # 蒙特卡洛模拟
            probabilities = [item['probability'] / 100.0 for item in scenarios_data]
            returns = [item['return_rate'] / 100.0 for item in scenarios_data]
            
            # 仓位比例从0.0001到1，步长0.0001
            position_range = np.arange(0.0001, 1.0001, 0.0001)
            geometric_returns = []
            
            # 进度条
            progress_bar = st.progress(0)
            
            # 计算每个仓位比例的几何回报率
            for idx, f in enumerate(position_range):
                if min_negative_return == 0:
                    adjusted_min_negative = -0.0001
                else:
                    adjusted_min_negative = min_negative_return / 100.0
                
                geometric_return = 1.0
                for i in range(len(scenarios_data)):
                    r = returns[i]
                    p = probabilities[i]
                    
                    if adjusted_min_negative != 0:
                        denominator = adjusted_min_negative / (f * -1)
                        if denominator != 0:
                            term = 1 + r / denominator
                            if term > 0:
                                geometric_return *= (term ** p)
                            else:
                                geometric_return = 0
                                break
                        else:
                            geometric_return = 0
                            break
                    else:
                        geometric_return = 0
                        break
                
                geometric_returns.append(geometric_return)
                
                # 更新进度条
                if idx % 1000 == 0:
                    progress_bar.progress(int(idx / len(position_range) * 100))
            
            progress_bar.empty()
            
            # 找到最佳仓位
            max_return = max(geometric_returns)
            best_position_index = geometric_returns.index(max_return)
            best_position = position_range[best_position_index]
            
            # 保存结果
            st.session_state.results = {
                'scenarios': scenarios_data,
                'total_probability': total_prob,
                'min_negative_return': min_negative_return,
                'position_range': position_range,
                'geometric_returns': geometric_returns,
                'best_position': best_position,
                'max_return': max_return
            }
            
            st.success("蒙特卡洛模拟完成！")
        elif len(scenarios_data) < 2:
            st.error("至少需要两个情景才能进行模拟！")
    
    st.markdown("---")
    st.markdown("### 📊 公式说明")
    st.latex(r''' 
    \text{几何回报率} = \prod_{i=1}^{n} \left[1 + \frac{r_i}{\frac{\min(r^-)}{f \times -1}}\right]^{p_i}
    ''')
    st.caption("其中：rᵢ=回报率，pᵢ=概率，f=仓位比例，min(r⁻)=最小负回报率")

# 主界面 - 数据输入
st.header("📝 输入投资情景")

# 创建输入表格
cols = st.columns([3, 2, 2, 3])

with cols[0]:
    st.subheader("情景")
with cols[1]:
    st.subheader("概率(%)")
with cols[2]:
    st.subheader("回报率(%)")
with cols[3]:
    st.subheader("备注")

# 显示所有情景输入行
for i, scenario in enumerate(st.session_state.scenarios):
    cols = st.columns([3, 2, 2, 3])
    
    with cols[0]:
        st.session_state.scenarios[i]['scenario'] = st.text_input(
            f"情景_{i+1}",
            value=scenario['scenario'],
            key=f"scenario_{i}",
            label_visibility="collapsed",
            placeholder="输入情景描述"
        )
    
    with cols[1]:
        st.session_state.scenarios[i]['probability'] = st.text_input(
            f"概率_{i+1}",
            value=scenario['probability'],
            key=f"probability_{i}",
            label_visibility="collapsed",
            placeholder="正数，如30.5"
        )
    
    with cols[2]:
        st.session_state.scenarios[i]['return_rate'] = st.text_input(
            f"回报率_{i+1}",
            value=scenario['return_rate'],
            key=f"return_rate_{i}",
            label_visibility="collapsed",
            placeholder="可正可负，如-15.2"
        )
    
    with cols[3]:
        st.session_state.scenarios[i]['remark'] = st.text_input(
            f"备注_{i+1}",
            value=scenario['remark'],
            key=f"remark_{i}",
            label_visibility="collapsed",
            placeholder="可选备注"
        )

st.markdown("---")

# 显示数据表格
if st.session_state.scenarios[0]['scenario']:
    st.header("📋 当前情景数据")
    
    # 创建数据框
    data_for_table = []
    for scenario in st.session_state.scenarios:
        if scenario['scenario']:
            data_for_table.append({
                '情景': scenario['scenario'],
                '概率(%)': scenario['probability'] if scenario['probability'] else '',
                '回报率(%)': scenario['return_rate'] if scenario['return_rate'] else '',
                '备注': scenario['remark'] if scenario['remark'] else ''
            })
    
    if data_for_table:
        df = pd.DataFrame(data_for_table)
        st.dataframe(df, use_container_width=True, hide_index=True)

# 显示结果
if st.session_state.results:
    st.header("📊 模拟结果")
    
    results = st.session_state.results
    
    # 创建指标卡片
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("最佳仓位比例", f"{results['best_position']:.4%}")
    
    with col2:
        st.metric("最大几何回报率", f"{results['max_return']:.6f}")
    
    with col3:
        st.metric("总概率", f"{results['total_probability']:.2f}%")
    
    with col4:
        st.metric("最小负回报率", f"{results['min_negative_return']:.2f}%")
    
    # 显示详细结果
    st.subheader("情景详情")
    detail_cols = st.columns([2, 2, 2, 1])
    
    with detail_cols[0]:
        st.write("**情景**")
        for scenario in results['scenarios']:
            st.write(scenario['scenario'])
    
    with detail_cols[1]:
        st.write("**概率**")
        for scenario in results['scenarios']:
            st.write(f"{scenario['probability']:.2f}%")
    
    with detail_cols[2]:
        st.write("**回报率**")
        for scenario in results['scenarios']:
            st.write(f"{scenario['return_rate']:.2f}%")
    
    with detail_cols[3]:
        st.write("**权重**")
        for scenario in results['scenarios']:
            weight = scenario['probability'] / results['total_probability']
            st.write(f"{weight:.2%}")
    
    # 创建图表
    st.subheader("📈 几何回报率 vs 仓位比例")
    
    # 使用Plotly创建交互式图表
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('几何回报率 vs 仓位比例', '几何回报率(对数尺度) vs 仓位比例'),
        vertical_spacing=0.15
    )
    
    # 第一张图：普通尺度
    fig.add_trace(
        go.Scatter(
            x=results['position_range'],
            y=results['geometric_returns'],
            mode='lines',
            name='几何回报率',
            line=dict(color='blue', width=2)
        ),
        row=1, col=1
    )
    
    # 添加最佳仓位标记
    fig.add_trace(
        go.Scatter(
            x=[results['best_position']],
            y=[results['max_return']],
            mode='markers',
            name=f'最佳仓位: {results["best_position"]:.2%}',
            marker=dict(color='red', size=10, symbol='circle')
        ),
        row=1, col=1
    )
    
    # 添加垂直线
    fig.add_vline(
        x=results['best_position'],
        line=dict(color="red", width=2, dash="dash"),
        row=1, col=1
    )
    
    # 第二张图：对数尺度
    fig.add_trace(
        go.Scatter(
            x=results['position_range'],
            y=results['geometric_returns'],
            mode='lines',
            name='几何回报率(对数)',
            line=dict(color='green', width=2)
        ),
        row=2, col=1
    )
    
    fig.add_trace(
        go.Scatter(
            x=[results['best_position']],
            y=[results['max_return']],
            mode='markers',
            name=f'最佳仓位',
            marker=dict(color='red', size=10, symbol='circle'),
            showlegend=False
        ),
        row=2, col=1
    )
    
    fig.add_vline(
        x=results['best_position'],
        line=dict(color="red", width=2, dash="dash"),
        row=2, col=1
    )
    
    # 更新布局
    fig.update_xaxes(title_text="仓位比例", row=1, col=1)
    fig.update_yaxes(title_text="几何回报率", row=1, col=1)
    fig.update_xaxes(title_text="仓位比例", row=2, col=1)
    fig.update_yaxes(title_text="几何回报率(对数尺度)", type="log", row=2, col=1)
    
    fig.update_layout(
        height=800,
        showlegend=True,
        hovermode="x unified"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # 显示原始数据（可选）
    with st.expander("查看原始数据"):
        st.write(f"模拟点数: {len(results['position_range']):,}")
        st.write(f"仓位范围: {results['position_range'][0]:.4%} 到 {results['position_range'][-1]:.4%}")
        st.write(f"步长: 0.0001 (0.01%)")
        
        # 创建数据表格
        top_n = 20  # 显示前20个最佳仓位
        best_indices = np.argsort(results['geometric_returns'])[-top_n:][::-1]
        
        top_data = []
        for idx in best_indices:
            top_data.append({
                '排名': len(top_data) + 1,
                '仓位比例': results['position_range'][idx],
                '几何回报率': results['geometric_returns'][idx]
            })
        
        top_df = pd.DataFrame(top_data)
        st.dataframe(top_df, use_container_width=True)

# 页脚
st.markdown("---")
st.caption("蒙特卡洛投资组合优化器 v1.0 | 基于几何回报率的最大化计算最佳仓位比例")
