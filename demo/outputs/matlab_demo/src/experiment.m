% Generated experiment code for: 线性回归实验：房价预测基线复现
% Replace sample data with the dataset required by the guide.

x = (1:10)';
y = 2.0 * x + 1.0 + 0.3 * (-1) .^ x;

p = polyfit(x, y, 1);
y_pred = polyval(p, x);
mse = mean((y_pred - y) .^ 2);
mae = mean(abs(y_pred - y));

fprintf('slope=%.4f, intercept=%.4f\n', p(1), p(2));
fprintf('mse=%.4f, mae=%.4f\n', mse, mae);
