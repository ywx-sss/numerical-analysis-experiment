


let currentFunction = 'plot';
let currentSessionId = null;  
const API_BASE = '/api';  


document.addEventListener('DOMContentLoaded', function() {
    initMenuButtons();
    initExecuteButton();
    initNextButton();
    initClearButton();
});


function initMenuButtons() {
    const buttons = document.querySelectorAll('.menu-btn');
    buttons.forEach(btn => {
        btn.addEventListener('click', function() {
            buttons.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            currentFunction = this.getAttribute('data-function');
            updateInputSection();
        });
    });
}


function updateInputSection() {
    const paramsSection = document.getElementById('params-section');
    const allParams = ['param-a', 'param-b', 'param-x0', 'param-x1', 'param-tol', 'param-maxiter', 'iter-formula', 'param-lambda'];
    
    
    allParams.forEach(id => {
        const elem = document.getElementById(id);
        if (elem) {
            elem.parentElement.classList.add('hidden');
            if (id === 'param-tol') {
                elem.value = '0.000001';
            } else if (id === 'param-maxiter') {
                elem.value = '50';
            } else if (id === 'param-lambda') {
                elem.value = '1';
            } else {
                elem.value = '';
            }
        }
    });
    
    
    switch(currentFunction) {
        case 'bisection':
            showParam('param-a');
            showParam('param-b');
            showParam('param-tol');
            showParam('param-maxiter');
            paramsSection.classList.remove('hidden');
            break;
        case 'newton':
            showParam('param-x0');
            showParam('param-tol');
            showParam('param-maxiter');
            paramsSection.classList.remove('hidden');
            break;
        case 'tangent-fixed':
            showParam('param-x0');
            showParam('param-tol');
            showParam('param-maxiter');
            paramsSection.classList.remove('hidden');
            break;
        case 'newton-downhill':
            showParam('param-x0');
            showParam('param-tol');
            showParam('param-maxiter');
            showParam('param-lambda');
            paramsSection.classList.remove('hidden');
            break;
        case 'iteration':
        case 'aitken':
            showParam('param-x0');
            showParam('param-tol');
            showParam('param-maxiter');
            showParam('iter-formula');
            paramsSection.classList.remove('hidden');
            break;
        case 'secant':
            showParam('param-x0');
            showParam('param-x1');
            showParam('param-tol');
            showParam('param-maxiter');
            paramsSection.classList.remove('hidden');
            break;
        default:
            paramsSection.classList.add('hidden');
    }
    
    document.getElementById('output-section').classList.add('hidden');
    document.getElementById('next-btn').classList.add('hidden');
    currentSessionId = null;
}

function showParam(paramId) {
    const elem = document.getElementById(paramId);
    if (elem) {
        elem.parentElement.classList.remove('hidden');
    }
}


function initExecuteButton() {
    document.getElementById('execute-btn').addEventListener('click', executeFunction);
}


function initNextButton() {
    document.getElementById('next-btn').addEventListener('click', async function() {
        await executeNextStep();
    });
}


function initClearButton() {
    document.getElementById('clear-btn').addEventListener('click', function() {
        document.getElementById('function-input').value = '';
        document.getElementById('iter-formula').value = '';
        document.getElementById('output-section').classList.add('hidden');
        document.getElementById('next-btn').classList.add('hidden');
        currentSessionId = null;
        updateInputSection();
    });
}


async function callAPI(endpoint, data) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || '请求失败');
        }
        
        return await response.json();
    } catch (error) {
        throw new Error(error.message || '网络错误');
    }
}


function showError(message) {
    const outputText = document.getElementById('output-text');
    outputText.innerHTML = `<div class="error">错误: ${message}</div>`;
}


function showSuccess(message) {
    const outputText = document.getElementById('output-text');
    outputText.innerHTML = `<div class="success">${message}</div>`;
}


function displayImage(base64Image) {
    const outputPlot = document.getElementById('output-plot');
    outputPlot.innerHTML = `<img src="data:image/png;base64,${base64Image}" style="max-width: 100%; height: auto;" />`;
}


function plotWithPlotly(segments, title, color, xlabel, ylabel, viewRange = null) {
    const outputPlot = document.getElementById('output-plot');
    outputPlot.innerHTML = ''; 
    
    const traces = [];
    
    let allX = [], allY = [];
    
    segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            
            allX = allX.concat(seg.x);
            allY = allY.concat(seg.y.filter(y => isFinite(y)));
            
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: color, width: 2 },
                name: title,
                connectgaps: false
            });
        }
    });
    
    
    let xMin = Infinity, xMax = -Infinity;
    if (allX.length > 0) {
        xMin = Math.min(...allX.filter(x => isFinite(x)));
        xMax = Math.max(...allX.filter(x => isFinite(x)));
    }
    
    let yMin = Infinity, yMax = -Infinity;
    if (allY.length > 0) {
        yMin = Math.min(...allY);
        yMax = Math.max(...allY);
    }
    
    if (!isFinite(xMin) || !isFinite(xMax)) {
        xMin = -20; xMax = 20;
    }
    if (!isFinite(yMin) || !isFinite(yMax)) {
        yMin = -10;
        yMax = 10;
    }
    
    const yRange = yMax - yMin;
    yMin -= yRange * 0.1;
    yMax += yRange * 0.1;
    
    
    const initialXRange = viewRange || [xMin, xMax];
    
    
    
    const containerWidth = outputPlot.offsetWidth || 1000;
    const width = Math.max(containerWidth, 1000);
    const height = 600;  
    
    const layout = {
        title: title,
        width: width,
        height: height,
        autosize: false,  
        xaxis: { 
            title: xlabel,
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: initialXRange,  
            autorange: true,  
            fixedrange: false  
        },
        yaxis: { 
            title: ylabel,
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: [yMin, yMax],  
            autorange: true,  
            fixedrange: false  
        },
        plot_bgcolor: '#FFFFFF',
        paper_bgcolor: '#FFFFFF',
        font: { family: 'Arial, sans-serif', size: 12 },
        dragmode: 'pan',  
        hovermode: 'closest'
    };
    
    Plotly.newPlot(outputPlot, traces, layout, {
        responsive: false,
        displayModeBar: true,
        modeBarButtonsToAdd: ['pan2d', 'zoom2d', 'select2d', 'lasso2d', 'resetScale2d'],
        scrollZoom: true,
        doubleClick: 'reset'
    });
    
    
    
}


function plotBisectionWithPlotly(result) {
    const outputPlot = document.getElementById('output-plot');
    outputPlot.innerHTML = '';
    
    const traces = [];
    
    
    result.segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#2196F3', width: 2 },
                name: `f(x) = ${result.func_expr}`,
                connectgaps: false
            });
        }
    });
    
    
    let yMin = Infinity, yMax = -Infinity;
    result.segments.forEach(seg => {
        if (seg.y && seg.y.length > 0) {
            const segYMin = Math.min(...seg.y.filter(y => isFinite(y)));
            const segYMax = Math.max(...seg.y.filter(y => isFinite(y)));
            if (segYMin < yMin) yMin = segYMin;
            if (segYMax > yMax) yMax = segYMax;
        }
    });
    if (!isFinite(yMin) || !isFinite(yMax)) {
        yMin = -10; yMax = 10;
    }
    const yRange = yMax - yMin;
    yMin -= yRange * 0.1;
    yMax += yRange * 0.1;
    
    
    traces.push({
        x: [result.a, result.a],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#d62728', width: 1.5, dash: 'dash' },
        name: `a = ${result.a.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    traces.push({
        x: [result.b, result.b],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#2ca02c', width: 1.5, dash: 'dash' },
        name: `b = ${result.b.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    const midCurrent = (result.a + result.b) / 2;
    traces.push({
        x: [midCurrent, midCurrent],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#1f77b4', width: 2 },
        name: `mid = ${midCurrent.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    const containerWidth = outputPlot.offsetWidth || 1000;
    const width = Math.max(containerWidth, 1000);
    const height = 600;  
    
    const layout = {
        title: `二分法第 ${result.k} 步  区间: [${result.a.toFixed(6)}, ${result.b.toFixed(6)}]  长度: ${(result.b-result.a).toExponential(3)}  f(mid)=${result.fmid.toExponential ? result.fmid.toExponential(3) : result.fmid}`,
        width: width,
        height: height,
        autosize: false,
        xaxis: { 
            title: 'x',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: result.view_range || null,  
            autorange: true,  
            fixedrange: false  
        },
        yaxis: { 
            title: 'f(x)',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            autorange: true,  
            fixedrange: false  
        },
        plot_bgcolor: '#FFFFFF',
        paper_bgcolor: '#FFFFFF',
        font: { family: 'Arial, sans-serif', size: 12 },
        dragmode: 'pan',
        hovermode: 'closest',
        shapes: [
            {
                type: 'rect',
                xref: 'x',
                yref: 'paper',
                x0: result.a,
                y0: 0,
                x1: result.b,
                y1: 1,
                fillcolor: 'rgba(255, 165, 0, 0.15)',
                line: { width: 0 },
                layer: 'below'
            }
        ]
    };
    
    Plotly.newPlot(outputPlot, traces, layout, {
        responsive: false,
        displayModeBar: true,
        modeBarButtonsToAdd: ['pan2d', 'zoom2d', 'select2d', 'lasso2d', 'resetScale2d'],
        scrollZoom: true,
        doubleClick: 'reset'
    });
    
    
    
}


async function executeFunction() {
    const outputSection = document.getElementById('output-section');
    const outputText = document.getElementById('output-text');
    const outputPlot = document.getElementById('output-plot');
    const nextBtn = document.getElementById('next-btn');
    
    outputSection.classList.remove('hidden');
    outputText.innerHTML = '正在计算...';
    outputPlot.innerHTML = '';
    nextBtn.classList.add('hidden');
    currentSessionId = null;  
    
    try {
        switch(currentFunction) {
            case 'plot':
                await plotFunction();
                break;
            case 'plot-derivative':
                await plotDerivative();
                break;
            case 'bisection':
                await bisectionMethod();
                break;
            case 'iteration':
                await iterationMethod();
                break;
            case 'aitken':
                await aitkenMethod();
                break;
            case 'newton':
                await newtonMethod();
                break;
            case 'tangent-fixed':
                await tangentFixedMethod();
                break;
            case 'newton-downhill':
                await newtonDownhillMethod();
                break;
            case 'secant':
                await secantMethod();
                break;
        }
    } catch (error) {
        showError(error.message);
    }
}


async function plotFunction() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    
    const viewRange = [-20, 20];  
    const dataRange = [-100, 100];  
    
    const result = await callAPI('/plot', {
        function: funcStr,
        x_range: viewRange,
        data_range: dataRange,
        num_points: 5000
    });
    
    if (result.success) {
        plotWithPlotly(result.segments, `函数图像: f(x) = ${result.function}`, '#2196F3', 'x', 'f(x)', result.view_range || viewRange);
        showSuccess(`函数已绘制: f(x) = ${result.function}`);
    } else {
        throw new Error('绘制失败');
    }
}


async function calculateDerivative() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    
    const result = await callAPI('/derivative', {
        function: funcStr
    });
    
    if (result.success) {
        showSuccess(`原函数: f(x) = ${result.original}<br>导数: f'(x) = ${result.derivative}`);
    } else {
        throw new Error('计算导数失败');
    }
}


async function plotDerivative() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    
    const viewRange = [-20, 20];  
    const dataRange = [-100, 100];  
    
    const result = await callAPI('/plot_derivative', {
        function: funcStr,
        x_range: viewRange,
        data_range: dataRange,
        num_points: 5000
    });
    
    if (result.success) {
        plotWithPlotly(result.segments, `导函数图像: f'(x) = ${result.derivative}`, '#FF5722', 'x', "f'(x)", result.view_range || viewRange);
        showSuccess(`导函数已绘制: f'(x) = ${result.derivative}`);
    } else {
        throw new Error('绘制导函数失败');
    }
}


async function plotBoth() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    
    const viewRange = [-20, 20];  
    const dataRange = [-100, 100];  
    
    const result = await callAPI('/plot_both', {
        function: funcStr,
        x_range: viewRange,
        data_range: dataRange,
        num_points: 5000
    });
    
    if (result.success) {
        const outputPlot = document.getElementById('output-plot');
        outputPlot.innerHTML = '';
        
        
        let funcYMin = Infinity, funcYMax = -Infinity;
        result.func_segments.forEach(seg => {
            if (seg.y && seg.y.length > 0) {
                const validY = seg.y.filter(y => isFinite(y));
                if (validY.length > 0) {
                    const segYMin = Math.min(...validY);
                    const segYMax = Math.max(...validY);
                    if (segYMin < funcYMin) funcYMin = segYMin;
                    if (segYMax > funcYMax) funcYMax = segYMax;
                }
            }
        });
        if (!isFinite(funcYMin) || !isFinite(funcYMax)) {
            funcYMin = -10; funcYMax = 10;
        }
        const funcYRange = funcYMax - funcYMin;
        funcYMin -= funcYRange * 0.1;
        funcYMax += funcYRange * 0.1;
        
        let derivYMin = Infinity, derivYMax = -Infinity;
        result.deriv_segments.forEach(seg => {
            if (seg.y && seg.y.length > 0) {
                const validY = seg.y.filter(y => isFinite(y));
                if (validY.length > 0) {
                    const segYMin = Math.min(...validY);
                    const segYMax = Math.max(...validY);
                    if (segYMin < derivYMin) derivYMin = segYMin;
                    if (segYMax > derivYMax) derivYMax = segYMax;
                }
            }
        });
        if (!isFinite(derivYMin) || !isFinite(derivYMax)) {
            derivYMin = -10; derivYMax = 10;
        }
        const derivYRange = derivYMax - derivYMin;
        derivYMin -= derivYRange * 0.1;
        derivYMax += derivYRange * 0.1;
        
        
        const funcTraces = [];
        result.func_segments.forEach(seg => {
            if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
                funcTraces.push({
                    x: seg.x,
                    y: seg.y,
                    type: 'scatter',
                    mode: 'lines',
                    line: { color: '#2196F3', width: 2 },
                    name: `f(x) = ${result.original}`,
                    xaxis: 'x1',
                    yaxis: 'y1',
                    connectgaps: false
                });
            }
        });
        
        const derivTraces = [];
        result.deriv_segments.forEach(seg => {
            if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
                derivTraces.push({
                    x: seg.x,
                    y: seg.y,
                    type: 'scatter',
                    mode: 'lines',
                    line: { color: '#FF5722', width: 2 },
                    name: `f'(x) = ${result.derivative}`,
                    xaxis: 'x2',
                    yaxis: 'y2',
                    connectgaps: false
                });
            }
        });
        
        const viewRange_actual = result.view_range || viewRange;
        
        
        const containerWidth = outputPlot.offsetWidth || 1000;
        const width = Math.max(containerWidth, 1000);
        const height = 800;  
        
        const layout = {
            title: '原函数与导函数',
            width: width,
            height: height,
            autosize: false,
            grid: {
                rows: 2,
                columns: 1,
                pattern: 'independent'
            },
            xaxis: {
                title: 'x',
                domain: [0, 1],
                anchor: 'y1',
                showgrid: true,
                gridcolor: 'rgba(128,128,128,0.3)',
                zeroline: true,
                zerolinecolor: 'rgba(0,0,0,0.3)',
                range: viewRange_actual,  
                autorange: true,  
                fixedrange: false  
            },
            yaxis: {
                title: 'f(x)',
                domain: [0.55, 1],
                anchor: 'x1',
                showgrid: true,
                gridcolor: 'rgba(128,128,128,0.3)',
                zeroline: true,
                zerolinecolor: 'rgba(0,0,0,0.3)',
                range: [funcYMin, funcYMax],
                autorange: true,  
                fixedrange: false  
            },
            xaxis2: {
                title: 'x',
                domain: [0, 1],
                anchor: 'y2',
                showgrid: true,
                gridcolor: 'rgba(128,128,128,0.3)',
                zeroline: true,
                zerolinecolor: 'rgba(0,0,0,0.3)',
                range: viewRange_actual,  
                autorange: true,  
                fixedrange: false  
            },
            yaxis2: {
                title: "f'(x)",
                domain: [0, 0.45],
                anchor: 'x2',
                showgrid: true,
                gridcolor: 'rgba(128,128,128,0.3)',
                zeroline: true,
                zerolinecolor: 'rgba(0,0,0,0.3)',
                range: [derivYMin, derivYMax],
                autorange: true,  
                fixedrange: false  
            },
            plot_bgcolor: '#FFFFFF',
            paper_bgcolor: '#FFFFFF',
            font: { family: 'Arial, sans-serif', size: 12 },
            dragmode: 'pan'
        };
        
        Plotly.newPlot(outputPlot, funcTraces.concat(derivTraces), layout, {
            responsive: false,
            displayModeBar: true,
            modeBarButtonsToAdd: ['pan2d', 'zoom2d', 'select2d', 'lasso2d', 'resetScale2d'],
            scrollZoom: true,
            doubleClick: 'reset'
        });
        
        
        
        
        showSuccess(`原函数: f(x) = ${result.original}<br>导函数: f'(x) = ${result.derivative}`);
    } else {
        throw new Error('绘制失败');
    }
}


async function executeNextStep() {
    if (!currentSessionId) {
        showError('请先开始迭代');
        return;
    }
    
    const outputText = document.getElementById('output-text');
    const outputPlot = document.getElementById('output-plot');
    const nextBtn = document.getElementById('next-btn');
    
    outputText.innerHTML = '计算中...';
    
    try {
        let endpoint = '';
        if (currentFunction === 'bisection') {
            endpoint = '/bisection_next';
        } else if (currentFunction === 'newton') {
            endpoint = '/newton_next';
        } else if (currentFunction === 'tangent-fixed') {
            endpoint = '/tangent_fixed_next';
        } else if (currentFunction === 'newton-downhill') {
            endpoint = '/newton_downhill_next';
        } else if (currentFunction === 'iteration') {
            endpoint = '/iteration_next';
        } else if (currentFunction === 'secant') {
            endpoint = '/secant_next';
        } else if (currentFunction === 'aitken') {
            endpoint = '/aitken_next';
        } else {
            throw new Error('当前功能不支持逐步迭代');
        }
        
        const result = await callAPI(endpoint, {
            session_id: currentSessionId
        });
        
        if (result.success) {
            if (currentFunction === 'bisection') {
                plotBisectionWithPlotly(result);
            } else if (currentFunction === 'newton') {
                plotNewtonWithPlotly(result);
            } else if (currentFunction === 'tangent-fixed') {
                plotNewtonWithPlotly(result);
            } else if (currentFunction === 'newton-downhill') {
                plotNewtonWithPlotly(result);
            } else if (currentFunction === 'iteration') {
                plotIterationWithPlotly(result);
            } else if (currentFunction === 'secant') {
                plotSecantWithPlotly(result);
            } else if (currentFunction === 'aitken') {
                plotAitkenWithPlotly(result);
            }
            outputText.innerHTML = `<pre class="success">${result.message}</pre>`;
            
            if (result.finished) {
                nextBtn.classList.add('hidden');
                if (result.root !== null) {
                    outputText.innerHTML += `<div style="margin-top: 10px;" class="success">收敛！近似根: x ≈ ${result.root.toFixed(10)}</div>`;
                }
                currentSessionId = null;
            }
        } else {
            throw new Error('迭代失败');
        }
    } catch (error) {
        showError(error.message);
        nextBtn.classList.add('hidden');
        currentSessionId = null;
    }
}


async function bisectionMethod() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    
    const a = parseFloat(document.getElementById('param-a').value);
    const b = parseFloat(document.getElementById('param-b').value);
    const tol = parseFloat(document.getElementById('param-tol').value) || 1e-6;
    const maxIter = parseInt(document.getElementById('param-maxiter').value) || 50;
    
    if (isNaN(a) || isNaN(b)) {
        throw new Error('请输入有效的区间端点');
    }
    
    
    const result = await callAPI('/bisection_init', {
        function: funcStr,
        a: a,
        b: b,
        tol: tol,
        max_iter: maxIter
    });
    
        if (result.success) {
            currentSessionId = result.session_id;
            plotBisectionWithPlotly(result);
            showSuccess(result.message);
            
            
            const nextBtn = document.getElementById('next-btn');
            nextBtn.classList.remove('hidden');
            if (result.finished) {
                nextBtn.classList.add('hidden');
            }
        } else {
            throw new Error('二分法初始化失败');
        }
}


function plotNewtonWithPlotly(result) {
    const outputPlot = document.getElementById('output-plot');
    outputPlot.innerHTML = '';
    
    const traces = [];
    
    
    result.func_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#2196F3', width: 2 },
                name: `f(x) = ${result.func_expr}`,
                connectgaps: false
            });
        }
    });
    
    
    result.tangent_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#4CAF50', width: 1.5, dash: 'dash' },
                name: '切线',
                connectgaps: false
            });
        }
    });
    
    
    let yMin = Infinity, yMax = -Infinity;
    result.func_segments.forEach(seg => {
        if (seg.y && seg.y.length > 0) {
            const validY = seg.y.filter(y => isFinite(y));
            if (validY.length > 0) {
                const segYMin = Math.min(...validY);
                const segYMax = Math.max(...validY);
                if (segYMin < yMin) yMin = segYMin;
                if (segYMax > yMax) yMax = segYMax;
            }
        }
    });
    if (!isFinite(yMin) || !isFinite(yMax)) {
        yMin = -10; yMax = 10;
    }
    const yRange = yMax - yMin;
    yMin -= yRange * 0.1;
    yMax += yRange * 0.1;
    
    
    traces.push({
        x: [result.xk, result.xk],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#1f77b4', width: 2 },
        name: `x_k = ${result.xk.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    traces.push({
        x: [result.x_next, result.x_next],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#ff7f0e', width: 1.5, dash: 'dash' },
        name: `x_{k+1} = ${result.x_next.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    const containerWidth = outputPlot.offsetWidth || 1000;
    const width = Math.max(containerWidth, 1000);
    const height = 600;
    
    const layout = {
        title: `牛顿法第 ${result.k} 步  x_k=${result.xk.toFixed(6)}  f(x_k)=${result.fk.toExponential(3)}`,
        width: width,
        height: height,
        autosize: false,
        xaxis: { 
            title: 'x',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: result.view_range || null,
            autorange: true,  
            fixedrange: false
        },
        yaxis: { 
            title: 'f(x)',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: [yMin, yMax],
            autorange: true,  
            fixedrange: false
        },
        plot_bgcolor: '#FFFFFF',
        paper_bgcolor: '#FFFFFF',
        font: { family: 'Arial, sans-serif', size: 12 },
        dragmode: 'pan',
        hovermode: 'closest'
    };
    
    Plotly.newPlot(outputPlot, traces, layout, {
        responsive: false,
        displayModeBar: true,
        modeBarButtonsToAdd: ['pan2d', 'zoom2d', 'select2d', 'lasso2d', 'resetScale2d'],
        scrollZoom: true,
        doubleClick: 'reset'
    });
    
    
    
}


function plotIterationWithPlotly(result) {
    const outputPlot = document.getElementById('output-plot');
    outputPlot.innerHTML = '';
    
    const traces = [];
    
    
    result.diag_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#000000', width: 1.5, dash: 'dot' },
                name: 'y = x',
                connectgaps: false
            });
        }
    });
    
    
    result.iter_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#2196F3', width: 2 },
                name: `g(x) = ${result.iter_expr}`,
                connectgaps: false
            });
        }
    });
    
    
    let xMin = Infinity, xMax = -Infinity, yMin = Infinity, yMax = -Infinity;
    result.iter_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0) {
            const validX = seg.x.filter(x => isFinite(x));
            const validY = seg.y.filter(y => isFinite(y));
            if (validX.length > 0) {
                const segXMin = Math.min(...validX);
                const segXMax = Math.max(...validX);
                if (segXMin < xMin) xMin = segXMin;
                if (segXMax > xMax) xMax = segXMax;
            }
            if (validY.length > 0) {
                const segYMin = Math.min(...validY);
                const segYMax = Math.max(...validY);
                if (segYMin < yMin) yMin = segYMin;
                if (segYMax > yMax) yMax = segYMax;
            }
        }
    });
    if (!isFinite(xMin) || !isFinite(xMax)) {
        xMin = -10; xMax = 10;
    }
    if (!isFinite(yMin) || !isFinite(yMax)) {
        yMin = -10; yMax = 10;
    }
    const xRange = xMax - xMin;
    const yRange = yMax - yMin;
    xMin -= xRange * 0.1;
    xMax += xRange * 0.1;
    yMin -= yRange * 0.1;
    yMax += yRange * 0.1;
    
    
    traces.push({
        x: [result.xk, result.xk],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#1f77b4', width: 2 },
        name: `x_k = ${result.xk.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    traces.push({
        x: [xMin, xMax],
        y: [result.x_next, result.x_next],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#ff7f0e', width: 1.5, dash: 'dash' },
        name: `g(x_k) = ${result.x_next.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    const containerWidth = outputPlot.offsetWidth || 1000;
    const width = Math.max(containerWidth, 1000);
    const height = 600;
    
    const layout = {
        title: `迭代法第 ${result.k} 步  x_k=${result.xk.toFixed(6)}  g(x_k)=${result.x_next.toFixed(6)}  |Δx|=${Math.abs(result.x_next-result.xk).toExponential(3)}`,
        width: width,
        height: height,
        autosize: false,
        xaxis: { 
            title: 'x',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: result.view_range || [xMin, xMax],
            autorange: true,  
            fixedrange: false
        },
        yaxis: { 
            title: 'y',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: [yMin, yMax],
            autorange: true,  
            fixedrange: false
        },
        plot_bgcolor: '#FFFFFF',
        paper_bgcolor: '#FFFFFF',
        font: { family: 'Arial, sans-serif', size: 12 },
        dragmode: 'pan',
        hovermode: 'closest'
    };
    
    Plotly.newPlot(outputPlot, traces, layout, {
        responsive: false,
        displayModeBar: true,
        modeBarButtonsToAdd: ['pan2d', 'zoom2d', 'select2d', 'lasso2d', 'resetScale2d'],
        scrollZoom: true,
        doubleClick: 'reset'
    });
    
    
    
}


async function newtonMethod() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    
    const x0 = parseFloat(document.getElementById('param-x0').value);
    const tol = parseFloat(document.getElementById('param-tol').value) || 1e-6;
    const maxIter = parseInt(document.getElementById('param-maxiter').value) || 50;
    
    if (isNaN(x0)) {
        throw new Error('请输入有效的初始值');
    }
    
    
    const result = await callAPI('/newton_init', {
        function: funcStr,
        x0: x0,
        tol: tol,
        max_iter: maxIter
    });
    
    if (result.success) {
        currentSessionId = result.session_id;
        plotNewtonWithPlotly(result);
        showSuccess(result.message);
        
        
        const nextBtn = document.getElementById('next-btn');
        nextBtn.classList.remove('hidden');
        if (result.finished) {
            nextBtn.classList.add('hidden');
        }
    } else {
        throw new Error('牛顿法初始化失败');
    }
}


async function tangentFixedMethod() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    const x0 = parseFloat(document.getElementById('param-x0').value);
    const tol = parseFloat(document.getElementById('param-tol').value) || 1e-6;
    const maxIter = parseInt(document.getElementById('param-maxiter').value) || 50;
    if (isNaN(x0)) {
        throw new Error('请输入有效的初始值');
    }
    const result = await callAPI('/tangent_fixed_init', {
        function: funcStr,
        x0: x0,
        tol: tol,
        max_iter: maxIter
    });
    if (result.success) {
        currentSessionId = result.session_id;
        plotNewtonWithPlotly(result);
        showSuccess(result.message);
        const nextBtn = document.getElementById('next-btn');
        nextBtn.classList.remove('hidden');
        if (result.finished) {
            nextBtn.classList.add('hidden');
        }
    } else {
        throw new Error('修正切线法初始化失败');
    }
}


async function newtonDownhillMethod() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    const x0 = parseFloat(document.getElementById('param-x0').value);
    const tol = parseFloat(document.getElementById('param-tol').value) || 1e-6;
    const maxIter = parseInt(document.getElementById('param-maxiter').value) || 50;
    const lam = parseFloat(document.getElementById('param-lambda').value) || 1.0;
    if (isNaN(x0)) {
        throw new Error('请输入有效的初始值');
    }
    const result = await callAPI('/newton_downhill_init', {
        function: funcStr,
        x0: x0,
        tol: tol,
        max_iter: maxIter,
        lam: lam
    });
    if (result.success) {
        currentSessionId = result.session_id;
        plotNewtonWithPlotly(result);
        showSuccess(result.message);
        const nextBtn = document.getElementById('next-btn');
        nextBtn.classList.remove('hidden');
        if (result.finished) {
            nextBtn.classList.add('hidden');
        }
    } else {
        throw new Error('牛顿下山法初始化失败');
    }
}


async function iterationMethod() {
    const iterStr = document.getElementById('iter-formula').value.trim();
    const x0 = parseFloat(document.getElementById('param-x0').value);
    const tol = parseFloat(document.getElementById('param-tol').value) || 1e-6;
    const maxIter = parseInt(document.getElementById('param-maxiter').value) || 50;
    
    if (!iterStr) {
        throw new Error('请输入迭代公式');
    }
    if (isNaN(x0)) {
        throw new Error('请输入有效的初始值');
    }
    
    
    const result = await callAPI('/iteration_init', {
        iter_formula: iterStr,
        x0: x0,
        tol: tol,
        max_iter: maxIter
    });
    
    if (result.success) {
        currentSessionId = result.session_id;
        plotIterationWithPlotly(result);
        showSuccess(result.message);
        
        
        const nextBtn = document.getElementById('next-btn');
        nextBtn.classList.remove('hidden');
        if (result.finished) {
            nextBtn.classList.add('hidden');
        }
    } else {
        throw new Error('迭代法初始化失败');
    }
}


function plotSecantWithPlotly(result) {
    const outputPlot = document.getElementById('output-plot');
    outputPlot.innerHTML = '';
    
    const traces = [];
    
    
    result.func_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#2196F3', width: 2 },
                name: `f(x) = ${result.func_expr}`,
                connectgaps: false
            });
        }
    });
    
    
    result.secant_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#4CAF50', width: 1.5, dash: 'dash' },
                name: '割线',
                connectgaps: false
            });
        }
    });
    
    
    let yMin = Infinity, yMax = -Infinity;
    result.func_segments.forEach(seg => {
        if (seg.y && seg.y.length > 0) {
            const validY = seg.y.filter(y => isFinite(y));
            if (validY.length > 0) {
                const segYMin = Math.min(...validY);
                const segYMax = Math.max(...validY);
                if (segYMin < yMin) yMin = segYMin;
                if (segYMax > yMax) yMax = segYMax;
            }
        }
    });
    if (!isFinite(yMin) || !isFinite(yMax)) {
        yMin = -10; yMax = 10;
    }
    const yRange = yMax - yMin;
    yMin -= yRange * 0.1;
    yMax += yRange * 0.1;
    
    
    traces.push({
        x: [result.x_k_minus1, result.x_k_minus1],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#9C27B0', width: 1.5, dash: 'dot' },
        name: `x_{k-1} = ${result.x_k_minus1.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    traces.push({
        x: [result.x_k, result.x_k],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#1f77b4', width: 2 },
        name: `x_k = ${result.x_k.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    traces.push({
        x: [result.x_next, result.x_next],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#ff7f0e', width: 1.5, dash: 'dash' },
        name: `x_{k+1} = ${result.x_next.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    const containerWidth = outputPlot.offsetWidth || 1000;
    const width = Math.max(containerWidth, 1000);
    const height = 600;
    
    const layout = {
        title: `弦截法第 ${result.k} 步  x_k=${result.x_k.toFixed(6)}  f(x_k)=${result.f_k.toExponential(3)}`,
        width: width,
        height: height,
        autosize: false,
        xaxis: { 
            title: 'x',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: result.view_range || null,
            autorange: true,  
            fixedrange: false
        },
        yaxis: { 
            title: 'f(x)',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: [yMin, yMax],
            autorange: true,  
            fixedrange: false
        },
        plot_bgcolor: '#FFFFFF',
        paper_bgcolor: '#FFFFFF',
        font: { family: 'Arial, sans-serif', size: 12 },
        dragmode: 'pan',
        hovermode: 'closest'
    };
    
    Plotly.newPlot(outputPlot, traces, layout, {
        responsive: false,
        displayModeBar: true,
        modeBarButtonsToAdd: ['pan2d', 'zoom2d', 'select2d', 'lasso2d', 'resetScale2d'],
        scrollZoom: true,
        doubleClick: 'reset'
    });
    
    
    
}


function plotAitkenWithPlotly(result) {
    const outputPlot = document.getElementById('output-plot');
    outputPlot.innerHTML = '';
    
    const traces = [];
    
    
    result.diag_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#000000', width: 1.5, dash: 'dot' },
                name: 'y = x',
                connectgaps: false
            });
        }
    });
    
    
    result.iter_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0 && seg.y && seg.y.length > 0) {
            traces.push({
                x: seg.x,
                y: seg.y,
                type: 'scatter',
                mode: 'lines',
                line: { color: '#2196F3', width: 2 },
                name: `g(x) = ${result.iter_expr}`,
                connectgaps: false
            });
        }
    });
    
    
    let xMin = Infinity, xMax = -Infinity, yMin = Infinity, yMax = -Infinity;
    result.iter_segments.forEach(seg => {
        if (seg.x && seg.x.length > 0) {
            const validX = seg.x.filter(x => isFinite(x));
            const validY = seg.y.filter(y => isFinite(y));
            if (validX.length > 0) {
                const segXMin = Math.min(...validX);
                const segXMax = Math.max(...validX);
                if (segXMin < xMin) xMin = segXMin;
                if (segXMax > xMax) xMax = segXMax;
            }
            if (validY.length > 0) {
                const segYMin = Math.min(...validY);
                const segYMax = Math.max(...validY);
                if (segYMin < yMin) yMin = segYMin;
                if (segYMax > yMax) yMax = segYMax;
            }
        }
    });
    if (!isFinite(xMin) || !isFinite(xMax)) {
        xMin = -10; xMax = 10;
    }
    if (!isFinite(yMin) || !isFinite(yMax)) {
        yMin = -10; yMax = 10;
    }
    const xRange = xMax - xMin;
    const yRange = yMax - yMin;
    xMin -= xRange * 0.1;
    xMax += xRange * 0.1;
    yMin -= yRange * 0.1;
    yMax += yRange * 0.1;
    
    
    traces.push({
        x: [result.x_k, result.x_k],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#1f77b4', width: 2 },
        name: `x_k = ${result.x_k.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    traces.push({
        x: [result.x_k1, result.x_k1],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#4CAF50', width: 1.5, dash: 'dash' },
        name: `x_{k+1} = ${result.x_k1.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    traces.push({
        x: [result.x_k2, result.x_k2],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#9C27B0', width: 1.5, dash: 'dot' },
        name: `x_{k+2} = ${result.x_k2.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    traces.push({
        x: [result.x_aitken, result.x_aitken],
        y: [yMin, yMax],
        type: 'scatter',
        mode: 'lines',
        line: { color: '#ff7f0e', width: 2, dash: 'dash' },
        name: `x_aitken = ${result.x_aitken.toFixed(6)}`,
        showlegend: true,
        hoverinfo: 'skip'
    });
    
    
    const containerWidth = outputPlot.offsetWidth || 1000;
    const width = Math.max(containerWidth, 1000);
    const height = 600;
    
    const layout = {
        title: `埃特肯法第 ${result.k} 步  x_k=${result.x_k.toFixed(6)}  x_aitken=${result.x_aitken.toFixed(6)}  |Δx|=${Math.abs(result.x_aitken-result.x_k).toExponential(3)}`,
        width: width,
        height: height,
        autosize: false,
        xaxis: { 
            title: 'x',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: result.view_range || [xMin, xMax],
            autorange: true,  
            fixedrange: false
        },
        yaxis: { 
            title: 'y',
            showgrid: true,
            gridcolor: 'rgba(128,128,128,0.3)',
            zeroline: true,
            zerolinecolor: 'rgba(0,0,0,0.3)',
            range: [yMin, yMax],
            autorange: true,  
            fixedrange: false
        },
        plot_bgcolor: '#FFFFFF',
        paper_bgcolor: '#FFFFFF',
        font: { family: 'Arial, sans-serif', size: 12 },
        dragmode: 'pan',
        hovermode: 'closest'
    };
    
    Plotly.newPlot(outputPlot, traces, layout, {
        responsive: false,
        displayModeBar: true,
        modeBarButtonsToAdd: ['pan2d', 'zoom2d', 'select2d', 'lasso2d', 'resetScale2d'],
        scrollZoom: true,
        doubleClick: 'reset'
    });
    
    
    
}


async function secantMethod() {
    const funcStr = document.getElementById('function-input').value.trim();
    if (!funcStr) {
        throw new Error('请输入函数表达式');
    }
    
    const x0 = parseFloat(document.getElementById('param-x0').value);
    const x1 = parseFloat(document.getElementById('param-x1').value);
    const tol = parseFloat(document.getElementById('param-tol').value) || 1e-6;
    const maxIter = parseInt(document.getElementById('param-maxiter').value) || 50;
    
    if (isNaN(x0) || isNaN(x1)) {
        throw new Error('请输入有效的初始值');
    }
    
    
    const result = await callAPI('/secant_init', {
        function: funcStr,
        x0: x0,
        x1: x1,
        tol: tol,
        max_iter: maxIter
    });
    
    if (result.success) {
        currentSessionId = result.session_id;
        plotSecantWithPlotly(result);
        showSuccess(result.message);
        
        
        const nextBtn = document.getElementById('next-btn');
        nextBtn.classList.remove('hidden');
        if (result.finished) {
            nextBtn.classList.add('hidden');
        }
    } else {
        throw new Error('弦截法初始化失败');
    }
}


async function aitkenMethod() {
    const iterStr = document.getElementById('iter-formula').value.trim();
    const x0 = parseFloat(document.getElementById('param-x0').value);
    const tol = parseFloat(document.getElementById('param-tol').value) || 1e-6;
    const maxIter = parseInt(document.getElementById('param-maxiter').value) || 50;
    
    if (!iterStr) {
        throw new Error('请输入迭代公式');
    }
    if (isNaN(x0)) {
        throw new Error('请输入有效的初始值');
    }
    
    
    const result = await callAPI('/aitken_init', {
        iter_formula: iterStr,
        x0: x0,
        tol: tol,
        max_iter: maxIter
    });
    
    if (result.success) {
        currentSessionId = result.session_id;
        plotAitkenWithPlotly(result);
        showSuccess(result.message);
        
        
        const nextBtn = document.getElementById('next-btn');
        nextBtn.classList.remove('hidden');
        if (result.finished) {
            nextBtn.classList.add('hidden');
        }
    } else {
        throw new Error('埃特肯法初始化失败');
    }
}
