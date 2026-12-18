# GPT-6.3 Astra × Blender｜科幻机器人装配动画展示

**好白一只鲸** · Blender 装配试模与视频后期工程

![Blender 试模实渲，胸甲线框、肩关节与机械手](docs/assembly-study.jpg)

上图是仓库中 Blender 工程的实际渲染。想研究线条怎样勾出轮廓、零件怎样就位，可以直接打开 [assembly-study.blend](制作/assembly-study.blend)，从第 97 帧开始播放。

| 内容 | 仓库内可用的部分 |
| --- | --- |
| [Blender 试模](制作) | 49 秒时间线，包含躯干、双臂、手指与道具。可独立打开、修改和渲染。试模阶段未完成头部建模。 |
| [成片后期](精修) | 75.125 秒成片使用 Muska 原视频作为画面来源。这里保存画面增强、装甲印花跟踪、片头、拟音、混音和编码脚本。 |
| [海报排版](海报设计/排版) | 从分层素材制作 16∶9 横版，再保留右侧主体并重排 4∶3 的文字和标志。 |

成片沿用原片的机器人、动作和运镜，4K 画面由 1080p 素材增强升采样。上面的试模独立于成片。仓库不包含原片的完整 3D 模型、原视频、音乐或成片。

## 在 Blender 里看装配

使用 Blender 5.3 打开 [场景文件](制作/assembly-study.blend)。7 张贴花和 1 张环境贴图已经打包，无需额外安装 Python 包。场景共 1,176 帧，24 fps。下面三个位置对应首页预览。

| 帧号 | 秒 | 观察点 |
| ---: | ---: | --- |
| 541 | 22.5 | 胸甲曲线和实体装甲如何交接 |
| 649 | 27 | 肩关节、推杆和外壳的装配顺序 |
| 1081 | 45 | 手指关节与指节分组 |

## 从脚本重建

在仓库根目录执行以下命令。将 Blender 可执行文件加入 PATH，或把命令中的 `blender` 替换为本机可执行文件路径。脚本会在新进程中初始化空场景，重建命令会更新仓库内的场景和两份 JSON，手工修改的场景请先另存。

```sh
# 渲染三张静帧。50 表示分辨率百分比，16 表示每像素采样数，后面是时间点（秒）
blender --factory-startup -b --python-exit-code 1 -P 制作/forge.py -- test 50 16 22.5 27 45

# 重新生成 .blend、parts.json 和 cuts.json
blender --factory-startup -b --python-exit-code 1 -P 制作/forge.py -- save

# 渲染第 529 到 552 帧。依次给出采样数、分辨率百分比、起止帧
blender --factory-startup -b --python-exit-code 1 -P 制作/forge.py -- seq 8 50 529 552
```

静帧写入 `审片/`，序列写入 `制作/frames/`，会跳过已有的序列帧。脚本优先尝试 OptiX，也可以把环境变量 `ANDROID_DEVICE` 设成 `CPU`。场景文件在没有外置贴图的独立目录中做过 CPU 渲染测试。

## 修改装配过程

- [chassis.py](制作/chassis.py) 中的 `group()` 和 `done()` 控制 66 个装配组。轮廓沿曲线逐渐画出，实体靠近装配位置，曲线从起点开始收回。
- [arms.py](制作/arms.py) 定义双臂、掌骨和指节的几何结构。[parts.json](制作/parts.json) 按组记录名称、开始秒、结束秒、顶点数和路径计数。
- [shots.py](制作/shots.py) 保存相机位置与拍摄时间。[stage.py](制作/stage.py) 负责灯光、景深、相机插值与关键帧烘焙。[cuts.json](制作/cuts.json) 列出镜头切点，其中最后一个标记位于试模结束边界。
- [motion.py](精修/片头修订/motion.py) 控制成片的开场特写、标题入场和线框衔接。[paint.py](精修/paint.py) 控制机身标志的透视、磨损和前景遮挡。

## 检查与后期

下面的检查使用独立的 Python 3.12 环境，只需 NumPy 和 Pillow。它会核对零件和镜头数据、贴花、跟踪矩阵及脚本语法。最后一行可在完成上方三张静帧渲染后更新首页预览。

```sh
python -m pip install numpy Pillow
python check_project.py
python 制作/preview.py
```

[后期与海报的输入、依赖和运行顺序](docs/postproduction.md)列出了重导需要的本地素材。跟踪矩阵和音效时间点针对本片制作，换镜头需要重新定位。

## 素材说明

- 视频来源为 Muska 的 *OpenAI Astra 6.3 + Blender – AI Modeling & Animating a Sci-Fi Android*。原片、原声和配乐未随仓库发布。
- 场景使用 Blender 自带的 `studio.exr`，由 Greg Zaal（Poly Haven）制作，随附说明标为 CC0。
- 好白一只鲸为频道标识。项目中出现的第三方名称和标志归各自权利人所有。仓库未附带字体、独立品牌原图、海报生成底图或任何 API 配置。
