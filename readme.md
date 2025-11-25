# 鱼眼相机标定验证

## 目标
通过对比**RTK测量真值**和**IPM图车位检测结果**，验证鱼眼相机标定精度

## 目录结构
gps_images 数采时，车上的四路鱼眼原图

20251120RT3000_parkingdata 数采时，CANoe导出的RT3000的自车位姿

*.csv 手埠导出的停车场车位角点的打点数据

## 处理流程
### Step 0： 停车场车位角点处理（真值处理）
转成UTM坐标系的点，命名为点集1

python3 1generate_groundtruth.py /home/hyz/05_LYK/camera_calibration_data/camera_calibration_evaluation/data/ground_truth/20251124131451.csv

保存到intermediate/1groundtruth_utm.png和1groundtruth_utm.csv

### Step 1： 拼接
鱼眼图转IPM

### Step 2：RD
RD推理IPM，得到车位角点

### Step 3： 像素到自车
外参

### Step 4： 自车到UTM
叠加RT3000自车位姿，得到UTM坐标，命名为点集2

### Step 5： 真值与测量对比
点集1、点集2匹配

可视化，误差统计