import numpy as np
import matplotlib
                       
try:
    matplotlib.use('Qt5Agg')
except ImportError:
    try:
        matplotlib.use('TkAgg')
    except ImportError:
                        
        matplotlib.use('Agg')
        matplotlib.interactive(True)
import matplotlib.pyplot as plt
import sympy as sp
from sympy import symbols, diff, sin, cos, tan, exp, log, sqrt, pi
import re
from matplotlib.widgets import Button

matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans']
matplotlib.rcParams['axes.unicode_minus'] = False

def enable_mouse_pan_zoom(fig, ax):
    """为指定坐标轴启用鼠标滚轮缩放与左键拖拽平移。"""
    state = {'pressed': False, 'x': 0.0, 'y': 0.0}

    def on_press(event):
        if event.inaxes != ax:
            return
        if event.button == 1:
            state['pressed'] = True
            state['x'] = event.x
            state['y'] = event.y

    def on_release(event):
        if event.button == 1:
            state['pressed'] = False

    def on_move(event):
        if not state['pressed'] or event.inaxes != ax:
            return
        dx = event.x - state['x']
        dy = event.y - state['y']
        state['x'] = event.x
        state['y'] = event.y

        xmin, xmax = ax.get_xlim()
        ymin, ymax = ax.get_ylim()
                                 
        ax.set_xlim(xmin + dx / ax.bbox.width * (xmax - xmin),
                    xmax + dx / ax.bbox.width * (xmax - xmin))
                                 
        ax.set_ylim(ymin - dy / ax.bbox.height * (ymax - ymin),
                    ymax - dy / ax.bbox.height * (ymax - ymin))
        fig.canvas.draw_idle()

    def on_scroll(event):
        if event.inaxes != ax:
            return
                            
        scale = 1.2 if (event.button == 'up' or event.button == 1) else (1.0 / 1.2)
        cur_xlim = ax.get_xlim()
        cur_ylim = ax.get_ylim()
        xdata = event.xdata
        ydata = event.ydata
        if xdata is None or ydata is None:
            return
        new_w = (cur_xlim[1] - cur_xlim[0]) * scale
        new_h = (cur_ylim[1] - cur_ylim[0]) * scale
        relx = (xdata - cur_xlim[0]) / (cur_xlim[1] - cur_xlim[0])
        rely = (ydata - cur_ylim[0]) / (cur_ylim[1] - cur_ylim[0])
        ax.set_xlim(xdata - relx * new_w, xdata + (1 - relx) * new_w)
        ax.set_ylim(ydata - rely * new_h, ydata + (1 - rely) * new_h)
        fig.canvas.draw_idle()

    fig.canvas.mpl_connect('button_press_event', on_press)
    fig.canvas.mpl_connect('button_release_event', on_release)
    fig.canvas.mpl_connect('motion_notify_event', on_move)
    fig.canvas.mpl_connect('scroll_event', on_scroll)

class FunctionProcessor:
    def __init__(self):
        self.x = symbols('x')
        
    def parse_function(self, func_str):
        """格式化读入函数字符串"""
        func_str = func_str.strip()
        func_str = func_str.replace('^', '**')
        
        try:
                                     
            func_expr = sp.sympify(func_str)
            return func_expr
        except Exception as e:
            print(f"解析错误: {e}")
            return None
    
    def plot_function(self, func_expr, x_range=(-20, 20), num_points=1000):
        """可视化函数图像"""
        x_vals = np.linspace(x_range[0], x_range[1], num_points)
        
        try:
            func_lambda = sp.lambdify(self.x, func_expr, 'numpy')
            y_vals = func_lambda(x_vals)
            
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.plot(x_vals, y_vals, 'b-', linewidth=2, label=f'f(x) = {func_expr}')
            ax.set_xlabel('x')
            ax.set_ylabel('f(x)')
            ax.set_title('函数图像')
            ax.grid(True, alpha=0.3)
            ax.legend()
            ax.axhline(y=0, color='k', linestyle='-', alpha=0.3)
            ax.axvline(x=0, color='k', linestyle='-', alpha=0.3)
            
            plt.tight_layout()
            enable_mouse_pan_zoom(fig, ax)
            plt.show()
            
        except Exception as e:
            print(f"绘图错误: {e}")
    
    def bisection_with_visualization(self, func_expr, a, b, tol=1e-6, max_iter=50):
        """二分法求根，逐步可视化区间缩小过程。
        交互式：点击“下一步”逐步缩小区间，终止时按钮变为“完成”。
        要求初始区间[a, b]满足 f(a)*f(b) <= 0。
        """
        try:
            func_lambda = sp.lambdify(self.x, func_expr, 'numpy')
        except Exception as e:
            print(f"函数编译错误: {e}\n请检查输入函数是否有效。")
            return None

        try:
            fa = float(func_lambda(a))
            fb = float(func_lambda(b))
        except Exception as e:
            print(f"在端点计算函数值失败: {e}")
            return None

        if np.isnan(fa) or np.isnan(fb) or np.isinf(fa) or np.isinf(fb):
            print("端点函数值无效，请更换区间或函数。")
            return None

        if fa == 0:
            print(f"a 本身即为根: x = {a}")
            return a
        if fb == 0:
            print(f"b 本身即为根: x = {b}")
            return b

        if fa * fb > 0:
            print("初始区间不满足介值定理：f(a) 与 f(b) 同号，请重新选择区间。")
            return None

        k = 0
        last_mid = a + 0.5 * (b - a)
        try:
            fmid = float(func_lambda(last_mid))
        except Exception as e:
            print(f"在中点计算函数值失败: {e}")
            return None

        def compute_range(left, right):
            x_margin_local = 0.05 * max(1.0, abs(right - left))
            return left - x_margin_local, right + x_margin_local

        x_left, x_right = compute_range(a, b)
        x_vals = np.linspace(x_left, x_right, 800)
        try:
            y_vals = func_lambda(x_vals)
        except Exception as e:
            print(f"绘图计算失败: {e}")
            return None

        fig, ax = plt.subplots(figsize=(10, 6), constrained_layout=True)
        func_line, = ax.plot(x_vals, y_vals, 'b-', linewidth=2, label=f'f(x) = {func_expr}')
        ax.axhline(0, color='k', linewidth=1, alpha=0.5)
        ax.axvline(0, color='k', linewidth=1, alpha=0.2)

        span = ax.axvspan(a, b, color='orange', alpha=0.15, label='当前区间')
        line_a = ax.axvline(a, color='#d62728', linestyle='--', linewidth=1.5, label=f'a = {a:.6g}')
        line_b = ax.axvline(b, color='#2ca02c', linestyle='--', linewidth=1.5, label=f'b = {b:.6g}')
        line_mid = ax.axvline(last_mid, color='#1f77b4', linestyle='-', linewidth=2, label=f'mid = {last_mid:.6g}')

        ax.set_title(f'二分法第 {k} 步  区间: [{a:.6g}, {b:.6g}]  长度: {(b-a):.3e}  f(mid)={fmid:.3e}', pad=12)
        ax.set_xlabel('x')
        ax.set_ylabel('f(x)')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best')

        next_ax = fig.add_axes([0.72, 0.02, 0.12, 0.06])
        quit_ax = fig.add_axes([0.86, 0.02, 0.12, 0.06])
        next_button = Button(next_ax, '下一步')
        quit_button = Button(quit_ax, '退出')

        finished = {'value': False}
        result = {'root': last_mid}

        def update_plot():
                       
            xl, xr = compute_range(a_state['a'], b_state['b'])
            x_new = np.linspace(xl, xr, 800)
            y_new = func_lambda(x_new)
            func_line.set_data(x_new, y_new)
            ax.set_xlim(xl, xr)

            nonlocal span
            try:
                span.remove()
            except Exception:
                pass
            span = ax.axvspan(a_state['a'], b_state['b'], color='orange', alpha=0.15)

            line_a.set_xdata([a_state['a'], a_state['a']])
            line_b.set_xdata([b_state['b'], b_state['b']])
            line_mid.set_xdata([mid_state['mid'], mid_state['mid']])

            ax.set_title(
                f"二分法第 {iter_state['k']} 步  区间: [{a_state['a']:.6g}, {b_state['b']:.6g}]  长度: {(b_state['b']-a_state['a']):.3e}  f(mid)={f_mid_state['fmid']:.3e}",
                pad=12
            )
            fig.canvas.draw_idle()

        a_state = {'a': a}
        b_state = {'b': b}
        iter_state = {'k': k}
        mid_state = {'mid': last_mid}
        f_mid_state = {'fmid': fmid}

        def on_next(event):
            if finished['value']:
                plt.close(fig)
                return

            iter_state['k'] += 1
                            
            mid_old = a_state['a'] + 0.5 * (b_state['b'] - a_state['a'])
            try:
                f_mid_old = float(func_lambda(mid_old))
            except Exception as e:
                print(f"在中点计算函数值失败: {e}")
                plt.close(fig)
                return

            nonlocal fa, fb
            if fa * f_mid_old <= 0:
                b_state['b'] = mid_old
                fb = f_mid_old
            else:
                a_state['a'] = mid_old
                fa = f_mid_old

            mid_new = a_state['a'] + 0.5 * (b_state['b'] - a_state['a'])
            try:
                f_mid_new = float(func_lambda(mid_new))
            except Exception as e:
                print(f"在中点计算函数值失败: {e}")
                plt.close(fig)
                return

            stop = (abs(b_state['b'] - a_state['a']) < tol) or (abs(f_mid_new) < tol) or (iter_state['k'] >= max_iter)

            mid_state['mid'] = mid_new
            f_mid_state['fmid'] = f_mid_new
            result['root'] = mid_new

            update_plot()

            if stop:
                finished['value'] = True
                next_button.label.set_text('完成')
                fig.canvas.draw_idle()
                print(f"达到停止条件：区间长度={(b_state['b']-a_state['a']):.3e}, f(mid)={f_mid_new:.3e}")

        def on_quit(event):
            plt.close(fig)

        next_button.on_clicked(on_next)
        quit_button.on_clicked(on_quit)

        enable_mouse_pan_zoom(fig, ax)
        plt.show()
        return result['root']
    
    def calculate_derivative(self, func_expr):
        """计算函数的导数"""
        try:
            derivative = diff(func_expr, self.x)
            return derivative
        except Exception as e:
            print(f"求导错误: {e}")
            return None
    
    def plot_derivative(self, func_expr, x_range=(-20, 20), num_points=1000):
        """可视化导函数图像"""
        derivative = self.calculate_derivative(func_expr)
        if derivative is None:
            return
        
        x_vals = np.linspace(x_range[0], x_range[1], num_points)
        
        try:
            deriv_lambda = sp.lambdify(self.x, derivative, 'numpy')
            y_vals = deriv_lambda(x_vals)
            
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.plot(x_vals, y_vals, 'r-', linewidth=2, label=f"f'(x) = {derivative}")
            ax.set_xlabel('x')
            ax.set_ylabel("f'(x)")
            ax.set_title('导函数图像')
            ax.grid(True, alpha=0.3)
            ax.legend()
            ax.axhline(y=0, color='k', linestyle='-', alpha=0.3)
            ax.axvline(x=0, color='k', linestyle='-', alpha=0.3)
            
            plt.tight_layout()
            enable_mouse_pan_zoom(fig, ax)
            plt.show()
            
        except Exception as e:
            print(f"导函数绘图错误: {e}")
    
    def plot_both(self, func_expr, x_range=(-20, 20), num_points=1000):
        """同时显示原函数和导函数图像"""
        derivative = self.calculate_derivative(func_expr)
        if derivative is None:
            return
        
        x_vals = np.linspace(x_range[0], x_range[1], num_points)
        
        try:
            func_lambda = sp.lambdify(self.x, func_expr, 'numpy')
            deriv_lambda = sp.lambdify(self.x, derivative, 'numpy')
            
            y_func = func_lambda(x_vals)
            y_deriv = deriv_lambda(x_vals)
            
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
            
            ax1.plot(x_vals, y_func, 'b-', linewidth=2, label=f'f(x) = {func_expr}')
            ax1.set_xlabel('x')
            ax1.set_ylabel('f(x)')
            ax1.set_title('function image')
            ax1.grid(True, alpha=0.3)
            ax1.legend()
            ax1.axhline(y=0, color='k', linestyle='-', alpha=0.3)
            ax1.axvline(x=0, color='k', linestyle='-', alpha=0.3)
            
            ax2.plot(x_vals, y_deriv, 'r-', linewidth=2, label=f"f'(x) = {derivative}")
            ax2.set_xlabel('x')
            ax2.set_ylabel("f'(x)")
            ax2.set_title('derivative function image')
            ax2.grid(True, alpha=0.3)
            ax2.legend()
            ax2.axhline(y=0, color='k', linestyle='-', alpha=0.3)
            ax2.axvline(x=0, color='k', linestyle='-', alpha=0.3)
            
            plt.tight_layout()
            enable_mouse_pan_zoom(fig, ax1)
            enable_mouse_pan_zoom(fig, ax2)
            plt.show()
            
        except Exception as e:
            print(f"绘图错误: {e}")

    def newton_with_visualization(self, func_expr, x0, tol=1e-6, max_iter=50):
        """牛顿法可视化，与二分法一致的逐步交互：下一步/完成/退出。"""
        try:
            f = sp.lambdify(self.x, func_expr, 'numpy')
            df_expr = diff(func_expr, self.x)
            df = sp.lambdify(self.x, df_expr, 'numpy')
        except Exception as e:
            print(f"函数或导数编译错误: {e}")
            return None

        xk = float(x0)
        k = 0
        try:
            fk = float(f(xk))
            dfk = float(df(xk))
        except Exception as e:
            print(f"初值处函数/导数计算失败: {e}")
            return None

        def compute_range(center, span):
            r = max(span, 1.0)
            return center - r, center + r

        x_left, x_right = compute_range(xk, 2.0)
        x_vals = np.linspace(x_left, x_right, 800)
        try:
            y_vals = f(x_vals)
        except Exception as e:
            print(f"绘图计算失败: {e}")
            return None

        fig, ax = plt.subplots(figsize=(10, 6), constrained_layout=True)
        func_line, = ax.plot(x_vals, y_vals, 'b-', linewidth=2, label=f'f(x) = {func_expr}')
        ax.axhline(0, color='k', linewidth=1, alpha=0.5)
        ax.axvline(0, color='k', linewidth=1, alpha=0.2)

        line_xk = ax.axvline(xk, color='#1f77b4', linestyle='-', linewidth=2, label=f'x_k = {xk:.6g}')
        line_xnext = ax.axvline(xk, color='#ff7f0e', linestyle='--', linewidth=1.5, label='x_{k+1}')

        tangent_line, = ax.plot([x_left, x_right], [0, 0], 'g--', linewidth=1.5, label='切线')

        def update_tangent():
            y_left = dfk * (x_left - xk) + fk
            y_right = dfk * (x_right - xk) + fk
            tangent_line.set_data([x_left, x_right], [y_left, y_right])

        update_tangent()

        ax.set_title(f"牛顿法第 {k} 步  x_k={xk:.6g}  f(x_k)={fk:.3e}", pad=12)
        ax.set_xlabel('x')
        ax.set_ylabel('f(x)')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best')

        next_ax = fig.add_axes([0.72, 0.02, 0.12, 0.06])
        quit_ax = fig.add_axes([0.86, 0.02, 0.12, 0.06])
        next_button = Button(next_ax, '下一步')
        quit_button = Button(quit_ax, '退出')

        finished = {'value': False}
        result = {'root': xk}
        k_state = {'k': k}

        def redraw_curve_if_needed(center):
            nonlocal x_left, x_right
            span = max(2.0, 2.0 * abs(dfk) + 1.0)
            x_left, x_right = compute_range(center, span)
            x_new = np.linspace(x_left, x_right, 800)
            y_new = f(x_new)
            func_line.set_data(x_new, y_new)
            ax.set_xlim(x_left, x_right)

        def on_next(event):
            if finished['value']:
                plt.close(fig)
                return

            nonlocal xk, fk, dfk
            k_state['k'] += 1
            if abs(dfk) < 1e-14:
                print("导数过小，终止迭代。")
                finished['value'] = True
                next_button.label.set_text('完成')
                fig.canvas.draw_idle()
                return

            x_next = xk - fk / dfk
            stop = (abs(x_next - xk) < tol) or (abs(fk) < tol) or (k_state['k'] >= max_iter)

            xk = x_next
            try:
                fk = float(f(xk))
                dfk = float(df(xk))
            except Exception as e:
                print(f"函数/导数计算失败: {e}")
                plt.close(fig)
                return

            redraw_curve_if_needed(xk)
            line_xk.set_xdata([xk, xk])
            line_xnext.set_xdata([xk, xk])
            update_tangent()

            result['root'] = xk
            ax.set_title(f"牛顿法第 {k_state['k']} 步  x_k={xk:.6g}  f(x_k)={fk:.3e}", pad=12)
            fig.canvas.draw_idle()

            if stop:
                finished['value'] = True
                next_button.label.set_text('完成')
                fig.canvas.draw_idle()
                print(f"达到停止条件：|Δx|={(abs(fk/dfk) if abs(dfk)>0 else 0):.3e}, |f(x)|={abs(fk):.3e}")

        def on_quit(event):
            plt.close(fig)

        next_button.on_clicked(on_next)
        quit_button.on_clicked(on_quit)

        enable_mouse_pan_zoom(fig, ax)
        plt.show()
        return result['root']

    def fixed_tangent_with_visualization(self, func_expr, x0, tol=1e-6, max_iter=50):
        """修正后的切线法：始终使用初始点 x0 处的导数作为斜率。"""
        try:
            f = sp.lambdify(self.x, func_expr, 'numpy')
            df_expr = diff(func_expr, self.x)
            df = sp.lambdify(self.x, df_expr, 'numpy')
        except Exception as e:
            print(f"函数或导数编译错误: {e}")
            return None

        xk = float(x0)
        try:
            fk = float(f(xk))
            df0 = float(df(x0))
        except Exception as e:
            print(f"初值处函数/导数计算失败: {e}")
            return None

        if abs(df0) < 1e-14:
            print("初始斜率过小，无法执行修正切线法。")
            return None

        def compute_range(center, span):
            r = max(span, 1.0)
            return center - r, center + r

        x_left, x_right = compute_range(xk, 2.0)
        try:
            x_vals = np.linspace(x_left, x_right, 800)
            y_vals = f(x_vals)
        except Exception as e:
            print(f"绘图计算失败: {e}")
            return None

        fig, ax = plt.subplots(figsize=(10, 6), constrained_layout=True)
        func_line, = ax.plot(x_vals, y_vals, 'b-', linewidth=2, label=f'f(x) = {func_expr}')
        ax.axhline(0, color='k', linewidth=1, alpha=0.5)
        ax.axvline(0, color='k', linewidth=1, alpha=0.2)

        line_xk = ax.axvline(xk, color='#1f77b4', linestyle='-', linewidth=2, label=f'x_k = {xk:.6g}')
        line_xnext = ax.axvline(xk, color='#ff7f0e', linestyle='--', linewidth=1.5, label='x_{k+1}')

        tangent_line, = ax.plot([x_left, x_right], [0, 0], 'g--', linewidth=1.5, label='固定切线')

        def update_fixed_tangent():
                                        
            y_left = df0 * (x_left - xk) + fk
            y_right = df0 * (x_right - xk) + fk
            tangent_line.set_data([x_left, x_right], [y_left, y_right])

        update_fixed_tangent()

        k = 0
        ax.set_title(f"修正切线法第 {k} 步  x_k={xk:.6g}  f(x_k)={fk:.3e}", pad=12)
        ax.set_xlabel('x')
        ax.set_ylabel('f(x)')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best')

        next_ax = fig.add_axes([0.72, 0.02, 0.12, 0.06])
        quit_ax = fig.add_axes([0.86, 0.02, 0.12, 0.06])
        next_button = Button(next_ax, '下一步')
        quit_button = Button(quit_ax, '退出')

        finished = {'value': False}
        result = {'root': xk}
        k_state = {'k': k}

        def redraw_curve_if_needed(center):
            nonlocal x_left, x_right
            span = max(2.0, 2.0 * abs(df0) + 1.0)
            x_left, x_right = compute_range(center, span)
            x_new = np.linspace(x_left, x_right, 800)
            y_new = f(x_new)
            func_line.set_data(x_new, y_new)
            ax.set_xlim(x_left, x_right)
            update_fixed_tangent()

        def on_next(event):
            if finished['value']:
                plt.close(fig)
                return

            nonlocal xk, fk
            k_state['k'] += 1

            x_next = xk - fk / df0
            stop = (abs(x_next - xk) < tol) or (abs(fk) < tol) or (k_state['k'] >= max_iter)

            xk = x_next
            try:
                fk = float(f(xk))
            except Exception as e:
                print(f"函数计算失败: {e}")
                plt.close(fig)
                return

            redraw_curve_if_needed(xk)
            line_xk.set_xdata([xk, xk])
            line_xnext.set_xdata([xk, xk])
            result['root'] = xk
            ax.set_title(f"修正切线法第 {k_state['k']} 步  x_k={xk:.6g}  f(x_k)={fk:.3e}", pad=12)
            fig.canvas.draw_idle()

            if stop:
                finished['value'] = True
                next_button.label.set_text('完成')
                fig.canvas.draw_idle()
                print(f"达到停止条件：|Δx|={(abs(fk/df0)):.3e}, |f(x)|={abs(fk):.3e}")

        def on_quit(event):
            plt.close(fig)

        next_button.on_clicked(on_next)
        quit_button.on_clicked(on_quit)

        enable_mouse_pan_zoom(fig, ax)
        plt.show()
        return result['root']

    def newton_downhill_with_visualization(self, func_expr, x0, tol=1e-6, max_iter=50):
        """牛顿下山法：使用回溯线搜索选择步长 λ=1,1/2,1/4,... 直到 |f(x_{k+1})| < |f(x_k)|。"""
        try:
            f = sp.lambdify(self.x, func_expr, 'numpy')
            df_expr = diff(func_expr, self.x)
            df = sp.lambdify(self.x, df_expr, 'numpy')
        except Exception as e:
            print(f"函数或导数编译错误: {e}")
            return None

        xk = float(x0)
        try:
            fk = float(f(xk))
            dfk = float(df(xk))
        except Exception as e:
            print(f"初值处函数/导数计算失败: {e}")
            return None

        def compute_range(center, span):
            r = max(span, 1.0)
            return center - r, center + r

        x_left, x_right = compute_range(xk, 2.0)
        try:
            x_vals = np.linspace(x_left, x_right, 800)
            y_vals = f(x_vals)
        except Exception as e:
            print(f"绘图计算失败: {e}")
            return None

        fig, ax = plt.subplots(figsize=(10, 6), constrained_layout=True)
        func_line, = ax.plot(x_vals, y_vals, 'b-', linewidth=2, label=f'f(x) = {func_expr}')
        ax.axhline(0, color='k', linewidth=1, alpha=0.5)
        ax.axvline(0, color='k', linewidth=1, alpha=0.2)

        line_xk = ax.axvline(xk, color='#1f77b4', linestyle='-', linewidth=2, label=f'x_k = {xk:.6g}')
        line_xnext = ax.axvline(xk, color='#ff7f0e', linestyle='--', linewidth=1.5, label='x_{k+1}')
        tangent_line, = ax.plot([x_left, x_right], [0, 0], 'g--', linewidth=1.5, label='切线')

        def update_tangent():
            y_left = dfk * (x_left - xk) + fk
            y_right = dfk * (x_right - xk) + fk
            tangent_line.set_data([x_left, x_right], [y_left, y_right])

        update_tangent()

        k = 0
        ax.set_title(f"牛顿下山法第 {k} 步  x_k={xk:.6g}  f(x_k)={fk:.3e}", pad=12)
        ax.set_xlabel('x')
        ax.set_ylabel('f(x)')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best')

        next_ax = fig.add_axes([0.72, 0.02, 0.12, 0.06])
        quit_ax = fig.add_axes([0.86, 0.02, 0.12, 0.06])
        next_button = Button(next_ax, '下一步')
        quit_button = Button(quit_ax, '退出')

        finished = {'value': False}
        result = {'root': xk}
        k_state = {'k': k}

        def redraw_curve_if_needed(center):
            nonlocal x_left, x_right
            span = max(2.0, 2.0 * abs(dfk) + 1.0)
            x_left, x_right = compute_range(center, span)
            x_new = np.linspace(x_left, x_right, 800)
            y_new = f(x_new)
            func_line.set_data(x_new, y_new)
            ax.set_xlim(x_left, x_right)
            update_tangent()

        def on_next(event):
            if finished['value']:
                plt.close(fig)
                return

            nonlocal xk, fk, dfk
            k_state['k'] += 1
            if abs(dfk) < 1e-14:
                print("导数过小，终止迭代。")
                finished['value'] = True
                next_button.label.set_text('完成')
                fig.canvas.draw_idle()
                return

            step = - fk / dfk
            lam = 1.0
            x_candidate = xk + lam * step
            f_candidate = float(f(x_candidate))
                     
            while abs(f_candidate) >= abs(fk) and lam > 1e-6:
                lam *= 0.5
                x_candidate = xk + lam * step
                f_candidate = float(f(x_candidate))

            x_next = x_candidate
            stop = (abs(x_next - xk) < tol) or (abs(f_candidate) < tol) or (k_state['k'] >= max_iter)

            xk = x_next
            fk = f_candidate
            try:
                dfk = float(df(xk))
            except Exception as e:
                print(f"导数计算失败: {e}")
                plt.close(fig)
                return

            redraw_curve_if_needed(xk)
            line_xk.set_xdata([xk, xk])
            line_xnext.set_xdata([xk, xk])
            result['root'] = xk
            ax.set_title(f"牛顿下山法第 {k_state['k']} 步  x_k={xk:.6g}  |f(x_k)|={abs(fk):.3e}  λ={lam:.3g}", pad=12)
            fig.canvas.draw_idle()

            if stop:
                finished['value'] = True
                next_button.label.set_text('完成')
                fig.canvas.draw_idle()
                print(f"达到停止条件：|Δx|={abs(step*lam):.3e}, |f(x)|={abs(fk):.3e}")

        def on_quit(event):
            plt.close(fig)

        next_button.on_clicked(on_next)
        quit_button.on_clicked(on_quit)

        enable_mouse_pan_zoom(fig, ax)
        plt.show()
        return result['root']

    def iteration_with_visualization(self, iter_expr, x0, tol=1e-6, max_iter=50):
        """迭代法可视化，逐步交互。"""
        try:
                        
            g = sp.lambdify(self.x, iter_expr, 'numpy')
        except Exception as e:
            print(f"迭代公式编译错误: {e}")
            return None

        xk = float(x0)
        k = 0
        try:
            x_next = float(g(xk))
        except Exception as e:
            print(f"初始值处迭代公式计算失败: {e}")
            return None

        def compute_range(center, span):
            r = max(span, 1.0)
            return center - r, center + r

        x_left, x_right = compute_range(xk, 3.0)
        x_vals = np.linspace(x_left, x_right, 800)
        try:
            y_iter = g(x_vals)            
            y_diag = x_vals         
        except Exception as e:
            print(f"绘图计算失败: {e}")
            return None

        fig, ax = plt.subplots(figsize=(10, 6), constrained_layout=True)
        
        diag_line, = ax.plot(x_vals, y_diag, 'k-', linewidth=1.5, alpha=0.5, label='y = x')
        
        iter_line, = ax.plot(x_vals, y_iter, 'b-', linewidth=2, label=f'g(x) = {iter_expr}')
        
        ax.axhline(0, color='k', linewidth=1, alpha=0.3)
        ax.axvline(0, color='k', linewidth=1, alpha=0.2)

        line_xk = ax.axvline(xk, color='#1f77b4', linestyle='-', linewidth=2, label=f'x_k = {xk:.6g}')
        
        line_gxk = ax.axhline(x_next, color='#ff7f0e', linestyle='--', linewidth=1.5, alpha=0.7, label=f'g(x_k) = {x_next:.6g}')

        ax.set_title(f"迭代法第 {k} 步  x_k={xk:.6g}  g(x_k)={x_next:.6g}", pad=12)
        ax.set_xlabel('x')
        ax.set_ylabel('y')
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best')

        next_ax = fig.add_axes([0.72, 0.02, 0.12, 0.06])
        quit_ax = fig.add_axes([0.86, 0.02, 0.12, 0.06])
        next_button = Button(next_ax, '下一步')
        quit_button = Button(quit_ax, '退出')

        finished = {'value': False}
        result = {'root': xk}
        k_state = {'k': k}

        def redraw_curve_if_needed(center):
            nonlocal x_left, x_right, x_vals, y_iter, y_diag
            x_left, x_right = compute_range(center, 3.0)
            x_vals = np.linspace(x_left, x_right, 800)
            try:
                y_iter = g(x_vals)
                y_diag = x_vals
                iter_line.set_data(x_vals, y_iter)
                diag_line.set_data(x_vals, y_diag)
                ax.set_xlim(x_left, x_right)
            except Exception:
                pass

        def on_next(event):
            if finished['value']:
                plt.close(fig)
                return

            nonlocal xk, x_next
            k_state['k'] += 1

            xk = x_next
            try:
                x_next = float(g(xk))
            except Exception as e:
                print(f"迭代公式计算失败: {e}")
                plt.close(fig)
                return

            stop = (abs(x_next - xk) < tol) or (abs(x_next - xk) / max(abs(xk), 1.0) < tol) or (k_state['k'] >= max_iter)

            redraw_curve_if_needed(xk)
            line_xk.set_xdata([xk, xk])
            line_gxk.set_ydata([x_next, x_next])

            result['root'] = xk
            ax.set_title(f"迭代法第 {k_state['k']} 步  x_k={xk:.6g}  g(x_k)={x_next:.6g}  |Δx|={abs(x_next-xk):.3e}", pad=12)
            fig.canvas.draw_idle()

            if stop:
                finished['value'] = True
                next_button.label.set_text('完成')
                fig.canvas.draw_idle()
                print(f"达到停止条件：|Δx|={abs(x_next-xk):.3e}")

        def on_quit(event):
            plt.close(fig)

        next_button.on_clicked(on_next)
        quit_button.on_clicked(on_quit)

        enable_mouse_pan_zoom(fig, ax)
        plt.show()
        return result['root']

    def secant_method(self, func_expr, x0, x1, tol=1e-6, max_iter=50):
        """弦截法求根。"""
        try:
            f = sp.lambdify(self.x, func_expr, 'numpy')
        except Exception as e:
            print(f"函数编译错误: {e}")
            return None

        x_k_minus1 = float(x0)
        x_k = float(x1)
        
        try:
            f_k_minus1 = float(f(x_k_minus1))
            f_k = float(f(x_k))
        except Exception as e:
            print(f"在初始点计算函数值失败: {e}")
            return None

        if abs(f_k_minus1) < tol:
            print(f"x0 = {x_k_minus1} 本身就是根")
            return x_k_minus1
        if abs(f_k) < tol:
            print(f"x1 = {x_k} 本身就是根")
            return x_k

        print(f"\n弦截法迭代过程:")
        print(f"k=0: x0={x_k_minus1:.10g}, f(x0)={f_k_minus1:.3e}")
        print(f"k=1: x1={x_k:.10g}, f(x1)={f_k:.3e}")

        for k in range(2, max_iter + 1):
                   
            if abs(f_k - f_k_minus1) < 1e-14:
                print(f"警告: 分母接近零，终止迭代")
                return x_k

            x_next = x_k - f_k * (x_k - x_k_minus1) / (f_k - f_k_minus1)
            
            try:
                f_next = float(f(x_next))
            except Exception as e:
                print(f"在 x={x_next:.10g} 处计算函数值失败: {e}")
                return None

            print(f"k={k}: x={x_next:.10g}, f(x)={f_next:.3e}, |Δx|={abs(x_next-x_k):.3e}")

            if abs(x_next - x_k) < tol or abs(f_next) < tol:
                print(f"\n收敛！达到停止条件")
                return x_next

            x_k_minus1, f_k_minus1 = x_k, f_k
            x_k, f_k = x_next, f_next

        print(f"\n达到最大迭代次数 {max_iter}，未收敛")
        return x_k

    def aitken_method(self, iter_expr, x0, tol=1e-6, max_iter=50):
        """埃特肯加速迭代。"""
        try:
            g = sp.lambdify(self.x, iter_expr, 'numpy')
        except Exception as e:
            print(f"迭代公式编译错误: {e}")
            return None

        x_k = float(x0)
        
        try:
                       
            x_k1 = float(g(x_k))
            x_k2 = float(g(x_k1))
        except Exception as e:
            print(f"初始迭代失败: {e}")
            return None

        print(f"\n埃特肯加速迭代过程:")
        print(f"初始值: x0={x_k:.10g}")

        for k in range(max_iter):
            delta_squared = x_k2 - 2*x_k1 + x_k

            if abs(delta_squared) < 1e-14:
                print(f"警告: Δ²x 接近零，无法应用埃特肯加速，使用普通迭代")
                x_aitken = x_k2
            else:
                delta_x = x_k1 - x_k
                x_aitken = x_k - (delta_x * delta_x) / delta_squared
            
            print(f"k={k+1}: x_k={x_k:.10g}, x_{k+1}={x_k1:.10g}, x_{k+2}={x_k2:.10g}, x_aitken={x_aitken:.10g}, |Δx|={abs(x_aitken-x_k):.3e}")

            if abs(x_aitken - x_k) < tol:
                print(f"\n收敛！达到停止条件")
                return x_aitken

            x_k = x_aitken
            try:
                x_k1 = float(g(x_k))
                x_k2 = float(g(x_k1))
            except Exception as e:
                print(f"迭代计算失败: {e}")
                return None

        print(f"\n达到最大迭代次数 {max_iter}，未收敛")
        return x_k

def main():
    processor = FunctionProcessor()
    
    print("数值分析实验程序")
    print("支持函数: sin, cos, tan, exp, log, sqrt, pi")
    print("运算符: +, -, *, /, **")
    print("示例: x**2 + sin(x), exp(x), log(x), sqrt(x)")
    
    while True:
        print("\n选择操作:")
        print("1. 输入函数并可视化")
        print("2. 计算并绘制导函数")
        print("3. 二分法求根")
        print("4. 迭代法求根")
        print("5. 埃特肯法加速迭代")
        print("6. 牛顿法求根")
        print("7. 弦截法求根")
        print("8. 修正切线法")
        print("9. 牛顿下山法")
        print("10. 退出")
        
        choice = input("请输入选择 (1-10): ")
        
        if choice == '10':
            break
        
        if choice in ['1', '2', '3', '6', '7', '8', '9']:
            func_str = input("请输入函数 (使用x作为变量): ")
            func_expr = processor.parse_function(func_str)
            
            if func_expr is None:
                print("函数解析失败，请检查输入格式")
                continue
            
            print(f"解析的函数: {func_expr}")
            
            if choice == '1':
                processor.plot_function(func_expr)
            elif choice == '2':
                                        
                derivative = processor.calculate_derivative(func_expr)
                if derivative:
                    print(f"原函数: f(x) = {func_expr}")
                    print(f"导函数: f'(x) = {derivative}")
                    processor.plot_derivative(func_expr)
            elif choice == '3':
                       
                try:
                    a_str = input("请输入初始区间左端点 a: ")
                    b_str = input("请输入初始区间右端点 b: ")
                    tol_str = input("请输入容差 tol (默认 1e-6): ") or '1e-6'
                    max_iter_str = input("请输入最大迭代次数 (默认 50): ") or '50'
                    a = float(a_str)
                    b = float(b_str)
                    tol = float(tol_str)
                    max_iter = int(max_iter_str)
                except Exception:
                    print("参数格式错误，请输入数值。")
                    continue

                if a > b:
                    a, b = b, a

                root = processor.bisection_with_visualization(func_expr, a, b, tol=tol, max_iter=max_iter)
                if root is not None:
                    print(f"二分法结果近似根: x ≈ {root:.10g}")
            elif choice == '6':
                       
                try:
                    x0_str = input("请输入初始近似 x0: ")
                    tol_str = input("请输入容差 tol (默认 1e-6): ") or '1e-6'
                    max_iter_str = input("请输入最大迭代次数 (默认 50): ") or '50'
                    x0 = float(x0_str)
                    tol = float(tol_str)
                    max_iter = int(max_iter_str)
                except Exception:
                    print("参数格式错误，请输入数值。")
                    continue

                root = processor.newton_with_visualization(func_expr, x0, tol=tol, max_iter=max_iter)
                if root is not None:
                    print(f"牛顿法结果近似根: x ≈ {root:.10g}")
            elif choice == '7':
                       
                try:
                    x0_str = input("请输入初始近似 x0: ")
                    x1_str = input("请输入第二个初始近似 x1: ")
                    tol_str = input("请输入容差 tol (默认 1e-6): ") or '1e-6'
                    max_iter_str = input("请输入最大迭代次数 (默认 50): ") or '50'
                    x0 = float(x0_str)
                    x1 = float(x1_str)
                    tol = float(tol_str)
                    max_iter = int(max_iter_str)
                except Exception:
                    print("参数格式错误，请输入数值。")
                    continue

                root = processor.secant_method(func_expr, x0, x1, tol=tol, max_iter=max_iter)
                if root is not None:
                    print(f"弦截法结果近似根: x ≈ {root:.10g}")
            elif choice == '8':
                       
                try:
                    x0_str = input("请输入初始近似 x0: ")
                    tol_str = input("请输入容差 tol (默认 1e-6): ") or '1e-6'
                    max_iter_str = input("请输入最大迭代次数 (默认 50): ") or '50'
                    x0 = float(x0_str)
                    tol = float(tol_str)
                    max_iter = int(max_iter_str)
                except Exception:
                    print("参数格式错误，请输入数值。")
                    continue

                root = processor.fixed_tangent_with_visualization(func_expr, x0, tol=tol, max_iter=max_iter)
                if root is not None:
                    print(f"修正切线法结果近似根: x ≈ {root:.10g}")
            elif choice == '9':
                       
                try:
                    x0_str = input("请输入初始近似 x0: ")
                    tol_str = input("请输入容差 tol (默认 1e-6): ") or '1e-6'
                    max_iter_str = input("请输入最大迭代次数 (默认 50): ") or '50'
                    x0 = float(x0_str)
                    tol = float(tol_str)
                    max_iter = int(max_iter_str)
                except Exception:
                    print("参数格式错误，请输入数值。")
                    continue

                root = processor.newton_downhill_with_visualization(func_expr, x0, tol=tol, max_iter=max_iter)
                if root is not None:
                    print(f"牛顿下山法结果近似根: x ≈ {root:.10g}")
        elif choice == '4':
                   
            iter_str = input("请输入迭代公式 g(x) (使用x作为变量，例如 x**2 + 1): ")
            iter_expr = processor.parse_function(iter_str)
            if iter_expr is None:
                print("迭代公式解析失败，请检查输入格式")
                continue
            print(f"解析的迭代公式: {iter_expr}")
            try:
                x0_str = input("请输入初始近似 x0: ")
                tol_str = input("请输入容差 tol (默认 1e-6): ") or '1e-6'
                max_iter_str = input("请输入最大迭代次数 (默认 50): ") or '50'
                x0 = float(x0_str)
                tol = float(tol_str)
                max_iter = int(max_iter_str)
            except Exception:
                print("参数格式错误，请输入数值。")
                continue

            root = processor.iteration_with_visualization(iter_expr, x0, tol=tol, max_iter=max_iter)
            if root is not None:
                print(f"迭代法结果近似根: x ≈ {root:.10g}")
        elif choice == '5':
                      
            iter_str = input("请输入迭代公式 g(x) (使用x作为变量，例如 x**2 + 1): ")
            iter_expr = processor.parse_function(iter_str)
            if iter_expr is None:
                print("迭代公式解析失败，请检查输入格式")
                continue
            print(f"解析的迭代公式: {iter_expr}")
            try:
                x0_str = input("请输入初始近似 x0: ")
                tol_str = input("请输入容差 tol (默认 1e-6): ") or '1e-6'
                max_iter_str = input("请输入最大迭代次数 (默认 50): ") or '50'
                x0 = float(x0_str)
                tol = float(tol_str)
                max_iter = int(max_iter_str)
            except Exception:
                print("参数格式错误，请输入数值。")
                continue

            root = processor.aitken_method(iter_expr, x0, tol=tol, max_iter=max_iter)
            if root is not None:
                print(f"埃特肯法结果近似根: x ≈ {root:.10g}")

if __name__ == "__main__":
                        
    import sys
    sys.dont_write_bytecode = True
    main()
