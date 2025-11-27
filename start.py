from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sys
import os
import json


from numerical_analysis import FunctionProcessor
import numpy as np
import matplotlib
matplotlib.use('Agg')  
import matplotlib.pyplot as plt
import io
import base64

app = Flask(__name__, static_folder='.')
CORS(app)  

processor = FunctionProcessor()


iteration_sessions = {}
import uuid

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

def fig_to_base64(fig):
    """将matplotlib图形转换为base64编码的字符串"""
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=100, bbox_inches='tight')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return img_base64

def clean_function_data(x_vals, y_vals):
    """清理函数数据，处理NaN和Inf值，确保连续"""
    # 过滤NaN和Inf值
    valid_mask = np.isfinite(y_vals)
    x_clean = x_vals[valid_mask]
    y_clean = y_vals[valid_mask]
    
    if len(x_clean) == 0:
        return [{'x': [], 'y': []}]
    
    # 分段处理，避免在间断点处连线
    segments = []
    current_segment_x = []
    current_segment_y = []
    
    # 计算平均步长，用于判断跳跃
    if len(x_clean) > 1:
        avg_step = (x_clean[-1] - x_clean[0]) / len(x_clean)
        max_jump = avg_step * 3  # 允许的跳跃阈值
    else:
        max_jump = float('inf')
    
    for i in range(len(x_clean)):
        if len(current_segment_x) == 0:
            current_segment_x.append(float(x_clean[i]))
            current_segment_y.append(float(y_clean[i]))
        else:
            # 检查是否有大的跳跃
            x_jump = abs(x_clean[i] - current_segment_x[-1])
            if x_jump > max_jump:
                # 保存当前段
                if len(current_segment_x) > 1:
                    segments.append({
                        'x': current_segment_x.copy(),
                        'y': current_segment_y.copy()
                    })
                # 开始新段
                current_segment_x = [float(x_clean[i])]
                current_segment_y = [float(y_clean[i])]
            else:
                current_segment_x.append(float(x_clean[i]))
                current_segment_y.append(float(y_clean[i]))
    
    # 保存最后一段
    if len(current_segment_x) > 1:
        segments.append({
            'x': current_segment_x,
            'y': current_segment_y
        })
    elif len(current_segment_x) == 1:
        # 如果只有单个点，也保留
        segments.append({
            'x': current_segment_x,
            'y': current_segment_y
        })
    
    # 如果没有有效段，返回空数据
    if not segments:
        return [{'x': [], 'y': []}]
    
    return segments

@app.route('/api/plot', methods=['POST'])
def api_plot():
    """绘制函数图像"""
    try:
        data = request.json
        func_str = data.get('function', '')
        view_range = data.get('x_range', [-20, 20])  # 视图范围
        # 数据生成范围要远大于视图范围，确保拖动后仍能看到
        data_range = data.get('data_range', [-100, 100])  # 数据生成范围
        num_points = data.get('num_points', 5000)  # 增加点数以覆盖更大范围
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        # 生成数据点
        x_vals = np.linspace(data_range[0], data_range[1], num_points)
        from sympy import lambdify
        func_lambda = lambdify(processor.x, func_expr, 'numpy')
        y_vals = func_lambda(x_vals)
        
        # 清理数据，分段处理
        segments = clean_function_data(x_vals, y_vals)
        
        # 转换为列表格式
        data_segments = []
        x_min_overall = float('inf')
        x_max_overall = float('-inf')
        for seg in segments:
            if len(seg['x']) > 0:
                seg_x_min = min(seg['x'])
                seg_x_max = max(seg['x'])
                if seg_x_min < x_min_overall:
                    x_min_overall = seg_x_min
                if seg_x_max > x_max_overall:
                    x_max_overall = seg_x_max
            data_segments.append({
                'x': [float(x) for x in seg['x']],
                'y': [float(y) for y in seg['y']]
            })
        
        return jsonify({
            'success': True,
            'function': str(func_expr),
            'segments': data_segments,
            'view_range': view_range,  # 初始视图范围
            'data_range': [float(x_min_overall), float(x_max_overall)]  # 实际数据范围
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/derivative', methods=['POST'])
def api_derivative():
    """计算导数"""
    try:
        data = request.json
        func_str = data.get('function', '')
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        derivative = processor.calculate_derivative(func_expr)
        if derivative is None:
            return jsonify({'error': '计算导数失败'}), 400
        
        return jsonify({
            'success': True,
            'derivative': str(derivative),
            'original': str(func_expr)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/plot_derivative', methods=['POST'])
def api_plot_derivative():
    """绘制导函数图像"""
    try:
        data = request.json
        func_str = data.get('function', '')
        view_range = data.get('x_range', [-20, 20])  # 视图范围
        data_range = data.get('data_range', [-100, 100])  # 数据生成范围
        num_points = data.get('num_points', 5000)
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        derivative = processor.calculate_derivative(func_expr)
        if derivative is None:
            return jsonify({'error': '计算导数失败'}), 400
        
        # 生成数据点
        x_vals = np.linspace(data_range[0], data_range[1], num_points)
        from sympy import lambdify
        deriv_lambda = lambdify(processor.x, derivative, 'numpy')
        y_vals = deriv_lambda(x_vals)
        
        # 清理数据
        segments = clean_function_data(x_vals, y_vals)
        
        data_segments = []
        for seg in segments:
            data_segments.append({
                'x': [float(x) for x in seg['x']],
                'y': [float(y) for y in seg['y']]
            })
        
        return jsonify({
            'success': True,
            'derivative': str(derivative),
            'segments': data_segments,
            'view_range': view_range  # 初始视图范围
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/plot_both', methods=['POST'])
def api_plot_both():
    """同时显示原函数和导函数"""
    try:
        data = request.json
        func_str = data.get('function', '')
        view_range = data.get('x_range', [-20, 20])  # 视图范围
        data_range = data.get('data_range', [-100, 100])  # 数据生成范围
        num_points = data.get('num_points', 5000)
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        derivative = processor.calculate_derivative(func_expr)
        if derivative is None:
            return jsonify({'error': '计算导数失败'}), 400
        
        # 生成数据点
        x_vals = np.linspace(data_range[0], data_range[1], num_points)
        from sympy import lambdify
        func_lambda = lambdify(processor.x, func_expr, 'numpy')
        deriv_lambda = lambdify(processor.x, derivative, 'numpy')
        y_func = func_lambda(x_vals)
        y_deriv = deriv_lambda(x_vals)
        
        # 清理数据
        func_segments = clean_function_data(x_vals, y_func)
        deriv_segments = clean_function_data(x_vals, y_deriv)
        
        func_data_segments = []
        for seg in func_segments:
            func_data_segments.append({
                'x': [float(x) for x in seg['x']],
                'y': [float(y) for y in seg['y']]
            })
        
        deriv_data_segments = []
        for seg in deriv_segments:
            deriv_data_segments.append({
                'x': [float(x) for x in seg['x']],
                'y': [float(y) for y in seg['y']]
            })
        
        return jsonify({
            'success': True,
            'original': str(func_expr),
            'derivative': str(derivative),
            'func_segments': func_data_segments,
            'deriv_segments': deriv_data_segments,
            'view_range': view_range  # 初始视图范围
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def bisection_method_no_viz(func_expr, a, b, tol=1e-6, max_iter=50):
    """二分法求根"""
    from sympy import lambdify
    import sympy as sp
    
    try:
        func_lambda = lambdify(processor.x, func_expr, 'numpy')
    except Exception as e:
        raise Exception(f"函数编译错误: {e}")
    
    left = min(a, b)
    right = max(a, b)
    
    fa = float(func_lambda(left))
    fb = float(func_lambda(right))
    
    if fa == 0:
        return left
    if fb == 0:
        return right
    
    if fa * fb > 0:
        raise Exception("初始区间不满足介值定理：f(a) 与 f(b) 同号")
    
    for k in range(max_iter):
        mid = 0.5 * (left + right)
        fmid = float(func_lambda(mid))
        
        if abs(fmid) < tol or abs(right - left) < tol:
            return mid
        
        if fa * fmid <= 0:
            right = mid
            fb = fmid
        else:
            left = mid
            fa = fmid
    
    return 0.5 * (left + right)

def draw_bisection_step(func_expr, func_lambda, a, b, mid, k, fmid):
    """绘制二分法单步图像"""
    def compute_view_range(left, right):
        """计算视图范围"""
        x_margin_local = 0.05 * max(1.0, abs(right - left))
        return left - x_margin_local, right + x_margin_local
    
    def compute_data_range(left, right):
        """计算数据生成范围"""
        center = (left + right) / 2
        width = max(abs(right - left), 1.0)
        # 生成数据范围是视图范围的5倍
        data_width = width * 5
        return center - data_width, center + data_width
    
    view_left, view_right = compute_view_range(a, b)
    data_left, data_right = compute_data_range(a, b)
    
    # 生成更大范围的数据点
    x_vals = np.linspace(data_left, data_right, 5000)
    y_vals = func_lambda(x_vals)
    
    # 清理数据
    segments = clean_function_data(x_vals, y_vals)
    
    data_segments = []
    for seg in segments:
        data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    return {
        'segments': data_segments,
        'a': float(a),
        'b': float(b),
        'mid': float(mid),
        'fmid': float(fmid),
        'k': k,
        'func_expr': str(func_expr),
        'view_range': [float(view_left), float(view_right)]  # 初始视图范围
    }

@app.route('/api/bisection_init', methods=['POST'])
def api_bisection_init():
    """初始化二分法逐步迭代"""
    try:
        data = request.json
        func_str = data.get('function', '')
        a = float(data.get('a', 0))
        b = float(data.get('b', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        from sympy import lambdify
        func_lambda = lambdify(processor.x, func_expr, 'numpy')
        
        left = min(a, b)
        right = max(a, b)
        fa = float(func_lambda(left))
        fb = float(func_lambda(right))
        
        if fa * fb > 0:
            return jsonify({'error': '初始区间不满足介值定理：f(a) 与 f(b) 同号'}), 400
        
        if fa == 0:
            return jsonify({'error': f'a = {left} 本身就是根'}), 400
        if fb == 0:
            return jsonify({'error': f'b = {right} 本身就是根'}), 400
        
        # 创建会话
        session_id = str(uuid.uuid4())
        iteration_sessions[session_id] = {
            'type': 'bisection',
            'func_expr': func_expr,
            'func_lambda': func_lambda,
            'left': left,
            'right': right,
            'fa': fa,
            'fb': fb,
            'tol': tol,
            'max_iter': max_iter,
            'k': 0
        }
        
        # 绘制初始状态
        mid = 0.5 * (left + right)
        fmid = float(func_lambda(mid))
        plot_data = draw_bisection_step(func_expr, func_lambda, left, right, mid, 0, fmid)
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'segments': plot_data['segments'],
            'a': plot_data['a'],
            'b': plot_data['b'],
            'mid': plot_data['mid'],
            'fmid': plot_data['fmid'],
            'k': plot_data['k'],
            'func_expr': plot_data['func_expr'],
            'finished': False,
            'message': f'第 0 步: 区间=[{left:.6g}, {right:.6g}], mid={mid:.6g}, f(mid)={fmid:.3e}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/bisection_next', methods=['POST'])
def api_bisection_next():
    """二分法下一步"""
    try:
        data = request.json
        session_id = data.get('session_id', '')
        
        if session_id not in iteration_sessions:
            return jsonify({'error': '会话不存在'}), 400
        
        session = iteration_sessions[session_id]
        if session['type'] != 'bisection':
            return jsonify({'error': '会话类型不匹配'}), 400
        
        func_expr = session['func_expr']
        func_lambda = session['func_lambda']
        left = session['left']
        right = session['right']
        fa = session['fa']
        fb = session['fb']
        tol = session['tol']
        max_iter = session['max_iter']
        k = session['k'] + 1
        
        mid = 0.5 * (left + right)
        fmid = float(func_lambda(mid))
        
        # 检查停止条件
        finished = (abs(right - left) < tol) or (abs(fmid) < tol) or (k >= max_iter)
        
        if not finished:
            # 更新区间
            if fa * fmid <= 0:
                session['right'] = mid
                session['fb'] = fmid
                right = mid
                fb = fmid
            else:
                session['left'] = mid
                session['fa'] = fmid
                left = mid
                fa = fmid
        
        session['k'] = k
        
        # 绘制当前状态
        plot_data = draw_bisection_step(func_expr, func_lambda, left, right, mid, k, fmid)
        
        message = f'第 {k} 步: 区间=[{left:.6g}, {right:.6g}], mid={mid:.6g}, f(mid)={fmid:.3e}'
        if finished:
            message += f'\n达到停止条件，近似根: x ≈ {mid:.10g}'
        
        return jsonify({
            'success': True,
            'segments': plot_data['segments'],
            'a': plot_data['a'],
            'b': plot_data['b'],
            'mid': plot_data['mid'],
            'fmid': plot_data['fmid'],
            'k': plot_data['k'],
            'func_expr': plot_data['func_expr'],
            'finished': finished,
            'root': float(mid) if finished else None,
            'message': message
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/bisection', methods=['POST'])
def api_bisection():
    """二分法求根"""
    try:
        data = request.json
        func_str = data.get('function', '')
        a = float(data.get('a', 0))
        b = float(data.get('b', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        root = bisection_method_no_viz(func_expr, a, b, tol, max_iter)
        
        return jsonify({
            'success': True,
            'root': float(root),
            'function': str(func_expr)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def newton_method_no_viz(func_expr, x0, tol=1e-6, max_iter=50):
    """牛顿法求根"""
    from sympy import lambdify, diff
    
    try:
        f = lambdify(processor.x, func_expr, 'numpy')
        df_expr = diff(func_expr, processor.x)
        df = lambdify(processor.x, df_expr, 'numpy')
    except Exception as e:
        raise Exception(f"函数或导数编译错误: {e}")
    
    xk = float(x0)
    
    for k in range(max_iter):
        fk = float(f(xk))
        dfk = float(df(xk))
        
        if abs(dfk) < 1e-14:
            raise Exception("导数过小，终止迭代")
        
        x_next = xk - fk / dfk
        
        if abs(x_next - xk) < tol or abs(fk) < tol:
            return x_next
        
        xk = x_next
    
    return xk

def draw_newton_step(func_expr, func_lambda, deriv_lambda, xk, x_next, fk, dfk, k):
    """绘制牛顿法单步图像"""
    def compute_view_range(center, span):
        """计算视图范围"""
        r = max(span, 1.0)
        return center - r, center + r
    
    def compute_data_range(center, span):
        """计算数据生成范围"""
        r = max(span * 2.5, 2.0)  # 数据范围是视图范围的2.5倍
        return center - r, center + r
    
    view_left, view_right = compute_view_range(xk, 2.0)
    data_left, data_right = compute_data_range(xk, 2.0)
    
    # 生成函数数据
    x_vals = np.linspace(data_left, data_right, 5000)
    y_vals = func_lambda(x_vals)
    
    # 清理数据
    func_segments = clean_function_data(x_vals, y_vals)
    
    # 生成切线数据
    tangent_x = np.array([data_left, data_right])
    tangent_y = dfk * (tangent_x - xk) + fk
    tangent_segments = clean_function_data(tangent_x, tangent_y)
    
    data_segments = []
    for seg in func_segments:
        data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    tangent_data_segments = []
    for seg in tangent_segments:
        tangent_data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    return {
        'func_segments': data_segments,
        'tangent_segments': tangent_data_segments,
        'xk': float(xk),
        'x_next': float(x_next),
        'fk': float(fk),
        'dfk': float(dfk),
        'k': k,
        'func_expr': str(func_expr),
        'view_range': [float(view_left), float(view_right)]
    }

@app.route('/api/newton_init', methods=['POST'])
def api_newton_init():
    """初始化牛顿法逐步迭代"""
    try:
        data = request.json
        func_str = data.get('function', '')
        x0 = float(data.get('x0', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        from sympy import lambdify, diff
        func_lambda = lambdify(processor.x, func_expr, 'numpy')
        df_expr = diff(func_expr, processor.x)
        deriv_lambda = lambdify(processor.x, df_expr, 'numpy')
        
        xk = float(x0)
        fk = float(func_lambda(xk))
        dfk = float(deriv_lambda(xk))
        
        if abs(dfk) < 1e-14:
            return jsonify({'error': '导数过小，无法继续迭代'}), 400
        
        x_next = xk - fk / dfk
        
        # 创建会话
        session_id = str(uuid.uuid4())
        iteration_sessions[session_id] = {
            'type': 'newton',
            'func_expr': func_expr,
            'func_lambda': func_lambda,
            'deriv_lambda': deriv_lambda,
            'xk': xk,
            'fk': fk,
            'dfk': dfk,
            'tol': tol,
            'max_iter': max_iter,
            'k': 0
        }
        
        # 绘制初始状态
        plot_data = draw_newton_step(func_expr, func_lambda, deriv_lambda, xk, x_next, fk, dfk, 0)
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'func_segments': plot_data['func_segments'],
            'tangent_segments': plot_data['tangent_segments'],
            'xk': plot_data['xk'],
            'x_next': plot_data['x_next'],
            'fk': plot_data['fk'],
            'dfk': plot_data['dfk'],
            'k': plot_data['k'],
            'func_expr': plot_data['func_expr'],
            'view_range': plot_data['view_range'],
            'finished': False,
            'message': f'第 0 步: x_k={xk:.6g}, f(x_k)={fk:.3e}, x_{{k+1}}={x_next:.6g}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/newton_next', methods=['POST'])
def api_newton_next():
    """牛顿法下一步"""
    try:
        data = request.json
        session_id = data.get('session_id', '')
        
        if session_id not in iteration_sessions:
            return jsonify({'error': '会话不存在'}), 400
        
        session = iteration_sessions[session_id]
        if session['type'] != 'newton':
            return jsonify({'error': '会话类型不匹配'}), 400
        
        func_expr = session['func_expr']
        func_lambda = session['func_lambda']
        deriv_lambda = session['deriv_lambda']
        xk = session['xk']
        fk = session['fk']
        dfk = session['dfk']
        tol = session['tol']
        max_iter = session['max_iter']
        k = session['k'] + 1
        
        if abs(dfk) < 1e-14:
            return jsonify({'error': '导数过小，终止迭代'}), 400
        
        x_next = xk - fk / dfk
        finished = (abs(x_next - xk) < tol) or (abs(fk) < tol) or (k >= max_iter)
        
        if not finished:
            # 更新状态
            xk = x_next
            try:
                fk = float(func_lambda(xk))
                dfk = float(deriv_lambda(xk))
            except Exception as e:
                return jsonify({'error': f'函数/导数计算失败: {e}'}), 500
            
            session['xk'] = xk
            session['fk'] = fk
            session['dfk'] = dfk
        
        session['k'] = k
        
        # 绘制当前状态
        plot_data = draw_newton_step(func_expr, func_lambda, deriv_lambda, xk, x_next, fk, dfk, k)
        
        message = f'第 {k} 步: x_k={xk:.6g}, f(x_k)={fk:.3e}, x_{{k+1}}={x_next:.6g}'
        if finished:
            message += f'\n达到停止条件，近似根: x ≈ {xk:.10g}'
        
        return jsonify({
            'success': True,
            'func_segments': plot_data['func_segments'],
            'tangent_segments': plot_data['tangent_segments'],
            'xk': plot_data['xk'],
            'x_next': plot_data['x_next'],
            'fk': plot_data['fk'],
            'dfk': plot_data['dfk'],
            'k': plot_data['k'],
            'func_expr': plot_data['func_expr'],
            'view_range': plot_data['view_range'],
            'finished': finished,
            'root': float(xk) if finished else None,
            'message': message
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/newton', methods=['POST'])
def api_newton():
    """牛顿法求根"""
    try:
        data = request.json
        func_str = data.get('function', '')
        x0 = float(data.get('x0', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        root = newton_method_no_viz(func_expr, x0, tol, max_iter)
        
        return jsonify({
            'success': True,
            'root': float(root),
            'function': str(func_expr)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def iteration_method_no_viz(iter_expr, x0, tol=1e-6, max_iter=50):
    """迭代法求根"""
    from sympy import lambdify
    
    try:
        g = lambdify(processor.x, iter_expr, 'numpy')
    except Exception as e:
        raise Exception(f"迭代公式编译错误: {e}")
    
    xk = float(x0)
    
    for k in range(max_iter):
        x_next = float(g(xk))
        
        if abs(x_next - xk) < tol or abs(x_next - xk) / max(abs(xk), 1.0) < tol:
            return x_next
        
        xk = x_next
    
    return xk

def draw_iteration_step(iter_expr, iter_lambda, xk, x_next, k):
    """绘制迭代法单步图像"""
    def compute_view_range(center, span):
        r = max(span, 1.0)
        return center - r, center + r
    
    def compute_data_range(center, span):
        r = max(span * 2.5, 2.0)
        return center - r, center + r
    
    view_left, view_right = compute_view_range(xk, 3.0)
    data_left, data_right = compute_data_range(xk, 3.0)
    
    # 生成数据
    x_vals = np.linspace(data_left, data_right, 5000)
    y_iter = iter_lambda(x_vals)  # y = g(x)
    y_diag = x_vals  # y = x（对角线）
    
    # 清理数据
    iter_segments = clean_function_data(x_vals, y_iter)
    diag_segments = clean_function_data(x_vals, y_diag)
    
    iter_data_segments = []
    for seg in iter_segments:
        iter_data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    diag_data_segments = []
    for seg in diag_segments:
        diag_data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    return {
        'iter_segments': iter_data_segments,
        'diag_segments': diag_data_segments,
        'xk': float(xk),
        'x_next': float(x_next),
        'k': k,
        'iter_expr': str(iter_expr),
        'view_range': [float(view_left), float(view_right)]
    }

@app.route('/api/iteration_init', methods=['POST'])
def api_iteration_init():
    """初始化迭代法逐步迭代"""
    try:
        data = request.json
        iter_str = data.get('iter_formula', '')
        x0 = float(data.get('x0', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        iter_expr = processor.parse_function(iter_str)
        if iter_expr is None:
            return jsonify({'error': '迭代公式解析失败'}), 400
        
        from sympy import lambdify
        iter_lambda = lambdify(processor.x, iter_expr, 'numpy')
        
        xk = float(x0)
        x_next = float(iter_lambda(xk))
        
        # 创建会话
        session_id = str(uuid.uuid4())
        iteration_sessions[session_id] = {
            'type': 'iteration',
            'iter_expr': iter_expr,
            'iter_lambda': iter_lambda,
            'xk': xk,
            'tol': tol,
            'max_iter': max_iter,
            'k': 0
        }
        
        # 绘制初始状态
        plot_data = draw_iteration_step(iter_expr, iter_lambda, float(xk), float(x_next), 0)
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'iter_segments': plot_data['iter_segments'],
            'diag_segments': plot_data['diag_segments'],
            'xk': plot_data['xk'],
            'x_next': plot_data['x_next'],
            'k': plot_data['k'],
            'iter_expr': plot_data['iter_expr'],
            'view_range': plot_data['view_range'],
            'finished': False,
            'message': f'第 0 步: x_k={xk:.6g}, g(x_k)={x_next:.6g}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/iteration_next', methods=['POST'])
def api_iteration_next():
    """迭代法下一步"""
    try:
        data = request.json
        session_id = data.get('session_id', '')
        
        if session_id not in iteration_sessions:
            return jsonify({'error': '会话不存在'}), 400
        
        session = iteration_sessions[session_id]
        if session['type'] != 'iteration':
            return jsonify({'error': '会话类型不匹配'}), 400
        
        iter_expr = session['iter_expr']
        iter_lambda = session['iter_lambda']
        xk = session['xk']
        tol = session['tol']
        max_iter = session['max_iter']
        k = session['k'] + 1
        
        try:
            # 执行一次迭代：x_{k+1} = g(x_k)
            x_next = float(iter_lambda(xk))
        except Exception as e:
            return jsonify({'error': f'迭代公式计算失败: {e}'}), 500
        
        # 停止条件
        finished = (abs(x_next - xk) < tol) or (abs(x_next - xk) / max(abs(xk), 1.0) < tol) or (k >= max_iter)
        
        if not finished:
            session['xk'] = x_next
            xk = x_next
        
        session['k'] = k
        
        # 绘制当前状态
        plot_data = draw_iteration_step(iter_expr, iter_lambda, xk, x_next, k)
        
        message = f'第 {k} 步: x_k={xk:.6g}, g(x_k)={x_next:.6g}, |Δx|={abs(x_next-xk):.3e}'
        if finished:
            message += f'\n达到停止条件，近似根: x ≈ {xk:.10g}'
        
        return jsonify({
            'success': True,
            'iter_segments': plot_data['iter_segments'],
            'diag_segments': plot_data['diag_segments'],
            'xk': plot_data['xk'],
            'x_next': plot_data['x_next'],
            'k': plot_data['k'],
            'iter_expr': plot_data['iter_expr'],
            'view_range': plot_data['view_range'],
            'finished': finished,
            'root': float(xk) if finished else None,
            'message': message
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/iteration', methods=['POST'])
def api_iteration():
    """迭代法求根"""
    try:
        data = request.json
        iter_str = data.get('iter_formula', '')
        x0 = float(data.get('x0', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        iter_expr = processor.parse_function(iter_str)
        if iter_expr is None:
            return jsonify({'error': '迭代公式解析失败'}), 400
        
        root = iteration_method_no_viz(iter_expr, x0, tol, max_iter)
        
        return jsonify({
            'success': True,
            'root': float(root),
            'iter_formula': str(iter_expr)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def draw_secant_step(func_expr, func_lambda, x_k_minus1, x_k, x_next, f_k_minus1, f_k, f_next, k):
    """绘制弦截法单步图像"""
    def compute_view_range(center, span):
        r = max(span, 1.0)
        return center - r, center + r
    
    def compute_data_range(center, span):
        r = max(span * 2.5, 2.0)
        return center - r, center + r
    
    # 使用x_k作为中心计算范围
    view_left, view_right = compute_view_range(x_k, 2.0)
    data_left, data_right = compute_data_range(x_k, 2.0)
    
    # 生成函数数据
    x_vals = np.linspace(data_left, data_right, 5000)
    y_vals = func_lambda(x_vals)
    
    # 清理数据
    func_segments = clean_function_data(x_vals, y_vals)
    
    # 生成割线数据
    if abs(f_k - f_k_minus1) > 1e-14:
        # 割线方程: y = f_k + (f_k - f_k_minus1)/(x_k - x_k_minus1) * (x - x_k)
        secant_x = np.array([data_left, data_right])
        secant_y = f_k + (f_k - f_k_minus1) / (x_k - x_k_minus1) * (secant_x - x_k)
        secant_segments = clean_function_data(secant_x, secant_y)
    else:
        secant_segments = []
    
    data_segments = []
    for seg in func_segments:
        data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    secant_data_segments = []
    for seg in secant_segments:
        secant_data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    return {
        'func_segments': data_segments,
        'secant_segments': secant_data_segments,
        'x_k_minus1': float(x_k_minus1),
        'x_k': float(x_k),
        'x_next': float(x_next),
        'f_k_minus1': float(f_k_minus1),
        'f_k': float(f_k),
        'f_next': float(f_next),
        'k': k,
        'func_expr': str(func_expr),
        'view_range': [float(view_left), float(view_right)]
    }

@app.route('/api/secant_init', methods=['POST'])
def api_secant_init():
    """初始化弦截法逐步迭代"""
    try:
        data = request.json
        func_str = data.get('function', '')
        x0 = float(data.get('x0', 0))
        x1 = float(data.get('x1', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        from sympy import lambdify
        func_lambda = lambdify(processor.x, func_expr, 'numpy')
        
        x_k_minus1 = float(x0)
        x_k = float(x1)
        f_k_minus1 = float(func_lambda(x_k_minus1))
        f_k = float(func_lambda(x_k))
        
        if abs(f_k_minus1) < tol:
            return jsonify({'error': f'x0 = {x_k_minus1} 本身就是根'}), 400
        if abs(f_k) < tol:
            return jsonify({'error': f'x1 = {x_k} 本身就是根'}), 400
        
        # 创建会话
        session_id = str(uuid.uuid4())
        iteration_sessions[session_id] = {
            'type': 'secant',
            'func_expr': func_expr,
            'func_lambda': func_lambda,
            'x_k_minus1': x_k_minus1,
            'x_k': x_k,
            'f_k_minus1': f_k_minus1,
            'f_k': f_k,
            'tol': tol,
            'max_iter': max_iter,
            'k': 1
        }
        
        # 计算下一步
        if abs(f_k - f_k_minus1) < 1e-14:
            return jsonify({'error': '分母接近零，无法继续迭代'}), 400
        
        x_next = x_k - f_k * (x_k - x_k_minus1) / (f_k - f_k_minus1)
        f_next = float(func_lambda(x_next))
        
        # 绘制初始状态
        plot_data = draw_secant_step(func_expr, func_lambda, x_k_minus1, x_k, x_next, f_k_minus1, f_k, f_next, 1)
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'func_segments': plot_data['func_segments'],
            'secant_segments': plot_data['secant_segments'],
            'x_k_minus1': plot_data['x_k_minus1'],
            'x_k': plot_data['x_k'],
            'x_next': plot_data['x_next'],
            'f_k_minus1': plot_data['f_k_minus1'],
            'f_k': plot_data['f_k'],
            'f_next': plot_data['f_next'],
            'k': plot_data['k'],
            'func_expr': plot_data['func_expr'],
            'view_range': plot_data['view_range'],
            'finished': False,
            'message': f'第 1 步: x_{{k-1}}={x_k_minus1:.6g}, x_k={x_k:.6g}, x_{{k+1}}={x_next:.6g}, f(x_k)={f_k:.3e}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/secant_next', methods=['POST'])
def api_secant_next():
    """弦截法下一步"""
    try:
        data = request.json
        session_id = data.get('session_id', '')
        
        if session_id not in iteration_sessions:
            return jsonify({'error': '会话不存在'}), 400
        
        session = iteration_sessions[session_id]
        if session['type'] != 'secant':
            return jsonify({'error': '会话类型不匹配'}), 400
        
        func_expr = session['func_expr']
        func_lambda = session['func_lambda']
        x_k_minus1 = session['x_k_minus1']
        x_k = session['x_k']
        f_k_minus1 = session['f_k_minus1']
        f_k = session['f_k']
        tol = session['tol']
        max_iter = session['max_iter']
        k = session['k'] + 1
        
        if abs(f_k - f_k_minus1) < 1e-14:
            return jsonify({'error': '分母接近零，终止迭代'}), 400
        
        x_next = x_k - f_k * (x_k - x_k_minus1) / (f_k - f_k_minus1)
        f_next = float(func_lambda(x_next))
        
        finished = (abs(x_next - x_k) < tol) or (abs(f_next) < tol) or (k >= max_iter)
        
        if not finished:
            # 更新状态
            session['x_k_minus1'] = x_k
            session['x_k'] = x_next
            session['f_k_minus1'] = f_k
            session['f_k'] = f_next
            x_k_minus1 = x_k
            x_k = x_next
            f_k_minus1 = f_k
            f_k = f_next
        
        session['k'] = k
        
        # 绘制当前状态
        plot_data = draw_secant_step(func_expr, func_lambda, x_k_minus1, x_k, x_next, f_k_minus1, f_k, f_next, k)
        
        message = f'第 {k} 步: x_{{k-1}}={x_k_minus1:.6g}, x_k={x_k:.6g}, x_{{k+1}}={x_next:.6g}, f(x_k)={f_k:.3e}'
        if finished:
            message += f'\n达到停止条件，近似根: x ≈ {x_next:.10g}'
        
        return jsonify({
            'success': True,
            'func_segments': plot_data['func_segments'],
            'secant_segments': plot_data['secant_segments'],
            'x_k_minus1': plot_data['x_k_minus1'],
            'x_k': plot_data['x_k'],
            'x_next': plot_data['x_next'],
            'f_k_minus1': plot_data['f_k_minus1'],
            'f_k': plot_data['f_k'],
            'f_next': plot_data['f_next'],
            'k': plot_data['k'],
            'func_expr': plot_data['func_expr'],
            'view_range': plot_data['view_range'],
            'finished': finished,
            'root': float(x_next) if finished else None,
            'message': message
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/secant', methods=['POST'])
def api_secant():
    """弦截法求根"""
    try:
        data = request.json
        func_str = data.get('function', '')
        x0 = float(data.get('x0', 0))
        x1 = float(data.get('x1', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        func_expr = processor.parse_function(func_str)
        if func_expr is None:
            return jsonify({'error': '函数解析失败'}), 400
        
        root = processor.secant_method(func_expr, x0, x1, tol, max_iter)
        
        if root is None:
            return jsonify({'error': '弦截法求根失败'}), 400
        
        return jsonify({
            'success': True,
            'root': root,
            'function': str(func_expr)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def draw_aitken_step(iter_expr, iter_lambda, x_k, x_k1, x_k2, x_aitken, k):
    """绘制埃特肯法单步图像"""
    def compute_view_range(center, span):
        r = max(span, 1.0)
        return center - r, center + r
    
    def compute_data_range(center, span):
        r = max(span * 2.5, 2.0)
        return center - r, center + r
    
    # 使用x_k作为中心
    view_left, view_right = compute_view_range(x_k, 3.0)
    data_left, data_right = compute_data_range(x_k, 3.0)
    
    # 生成数据
    x_vals = np.linspace(data_left, data_right, 5000)
    y_iter = iter_lambda(x_vals)  # y = g(x)
    y_diag = x_vals  # y = x（对角线）
    
    # 清理数据
    iter_segments = clean_function_data(x_vals, y_iter)
    diag_segments = clean_function_data(x_vals, y_diag)
    
    iter_data_segments = []
    for seg in iter_segments:
        iter_data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    diag_data_segments = []
    for seg in diag_segments:
        diag_data_segments.append({
            'x': [float(x) for x in seg['x']],
            'y': [float(y) for y in seg['y']]
        })
    
    return {
        'iter_segments': iter_data_segments,
        'diag_segments': diag_data_segments,
        'x_k': float(x_k),
        'x_k1': float(x_k1),
        'x_k2': float(x_k2),
        'x_aitken': float(x_aitken),
        'k': k,
        'iter_expr': str(iter_expr),
        'view_range': [float(view_left), float(view_right)]
    }

@app.route('/api/aitken_init', methods=['POST'])
def api_aitken_init():
    """初始化埃特肯法逐步迭代"""
    try:
        data = request.json
        iter_str = data.get('iter_formula', '')
        x0 = float(data.get('x0', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        iter_expr = processor.parse_function(iter_str)
        if iter_expr is None:
            return jsonify({'error': '迭代公式解析失败'}), 400
        
        from sympy import lambdify
        iter_lambda = lambdify(processor.x, iter_expr, 'numpy')
        
        x_k = float(x0)
        x_k1 = float(iter_lambda(x_k))
        x_k2 = float(iter_lambda(x_k1))
        
        # 计算埃特肯值
        delta_squared = x_k2 - 2*x_k1 + x_k
        if abs(delta_squared) < 1e-14:
            x_aitken = x_k2
        else:
            delta_x = x_k1 - x_k
            x_aitken = x_k - (delta_x * delta_x) / delta_squared
        
        # 创建会话
        session_id = str(uuid.uuid4())
        iteration_sessions[session_id] = {
            'type': 'aitken',
            'iter_expr': iter_expr,
            'iter_lambda': iter_lambda,
            'x_k': x_k,
            'x_k1': x_k1,
            'x_k2': x_k2,
            'tol': tol,
            'max_iter': max_iter,
            'k': 0
        }
        
        # 绘制初始状态
        plot_data = draw_aitken_step(iter_expr, iter_lambda, x_k, x_k1, x_k2, x_aitken, 0)
        
        return jsonify({
            'success': True,
            'session_id': session_id,
            'iter_segments': plot_data['iter_segments'],
            'diag_segments': plot_data['diag_segments'],
            'x_k': plot_data['x_k'],
            'x_k1': plot_data['x_k1'],
            'x_k2': plot_data['x_k2'],
            'x_aitken': plot_data['x_aitken'],
            'k': plot_data['k'],
            'iter_expr': plot_data['iter_expr'],
            'view_range': plot_data['view_range'],
            'finished': False,
            'message': f'第 0 步: x_k={x_k:.6g}, x_{{k+1}}={x_k1:.6g}, x_{{k+2}}={x_k2:.6g}, x_aitken={x_aitken:.6g}'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/aitken_next', methods=['POST'])
def api_aitken_next():
    """埃特肯法下一步"""
    try:
        data = request.json
        session_id = data.get('session_id', '')
        
        if session_id not in iteration_sessions:
            return jsonify({'error': '会话不存在'}), 400
        
        session = iteration_sessions[session_id]
        if session['type'] != 'aitken':
            return jsonify({'error': '会话类型不匹配'}), 400
        
        iter_expr = session['iter_expr']
        iter_lambda = session['iter_lambda']
        x_k = session['x_k']
        x_k1 = session['x_k1']
        x_k2 = session['x_k2']
        tol = session['tol']
        max_iter = session['max_iter']
        k = session['k'] + 1
        
        # 计算埃特肯值
        delta_squared = x_k2 - 2*x_k1 + x_k
        if abs(delta_squared) < 1e-14:
            x_aitken = x_k2
        else:
            delta_x = x_k1 - x_k
            x_aitken = x_k - (delta_x * delta_x) / delta_squared
        
        finished = (abs(x_aitken - x_k) < tol) or (k >= max_iter)
        
        if not finished:
            # 继续迭代：从埃特肯值开始
            x_k = x_aitken
            try:
                x_k1 = float(iter_lambda(x_k))
                x_k2 = float(iter_lambda(x_k1))
            except Exception as e:
                return jsonify({'error': f'迭代计算失败: {e}'}), 500
            
            session['x_k'] = x_k
            session['x_k1'] = x_k1
            session['x_k2'] = x_k2
        
        session['k'] = k
        
        # 绘制当前状态
        plot_data = draw_aitken_step(iter_expr, iter_lambda, x_k, x_k1, x_k2, x_aitken, k)
        
        message = f'第 {k} 步: x_k={x_k:.6g}, x_{{k+1}}={x_k1:.6g}, x_{{k+2}}={x_k2:.6g}, x_aitken={x_aitken:.6g}, |Δx|={abs(x_aitken-x_k):.3e}'
        if finished:
            message += f'\n达到停止条件，近似根: x ≈ {x_aitken:.10g}'
        
        return jsonify({
            'success': True,
            'iter_segments': plot_data['iter_segments'],
            'diag_segments': plot_data['diag_segments'],
            'x_k': plot_data['x_k'],
            'x_k1': plot_data['x_k1'],
            'x_k2': plot_data['x_k2'],
            'x_aitken': plot_data['x_aitken'],
            'k': plot_data['k'],
            'iter_expr': plot_data['iter_expr'],
            'view_range': plot_data['view_range'],
            'finished': finished,
            'root': float(x_aitken) if finished else None,
            'message': message
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/aitken', methods=['POST'])
def api_aitken():
    """埃特肯法加速迭代"""
    try:
        data = request.json
        iter_str = data.get('iter_formula', '')
        x0 = float(data.get('x0', 1))
        tol = float(data.get('tol', 1e-6))
        max_iter = int(data.get('max_iter', 50))
        
        iter_expr = processor.parse_function(iter_str)
        if iter_expr is None:
            return jsonify({'error': '迭代公式解析失败'}), 400
        
        root = processor.aitken_method(iter_expr, x0, tol, max_iter)
        
        if root is None:
            return jsonify({'error': '埃特肯法失败'}), 400
        
        return jsonify({
            'success': True,
            'root': root,
            'iter_formula': str(iter_expr)
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        print("数值分析Web版本服务器启动...")
        print("访问 http://localhost:5000")
    app.run(debug=True, port=5000, use_reloader=False)

