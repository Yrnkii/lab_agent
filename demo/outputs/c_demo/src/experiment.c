/*
 * Generated experiment code for: 线性回归实验：房价预测基线复现
 * Embedded/C baseline: adapt init_peripherals() and read_sensor_value()
 * to the target board required by the guide.
 */

#include <stdio.h>

static void init_peripherals(void) {
    puts("init peripherals: GPIO/UART/ADC placeholders");
}

static int read_sensor_value(void) {
    return 42;
}

int main(void) {
    init_peripherals();
    for (int step = 0; step < 5; ++step) {
        int value = read_sensor_value();
        printf("step=%d,value=%d\n", step, value);
    }
    return 0;
}
