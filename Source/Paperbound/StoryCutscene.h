#pragma once
#include "CoreMinimal.h"

// 过场动画把镜头、字幕和动作挂在同一条主时钟上，播放时不再依赖手势动画的进度。
enum class ECutsceneAnchor : uint8 { Chest, Head, Spot, Page, Latch, Fixed };
// Rate 调主时钟的快慢（慢镜头），Music 换曲，Hero 隐藏或显示主角，Props 搭前传用的道具。
enum class ECutsceneAction : uint8 { WalkTo, Face, Note, Gate, PageClose, Scene, Fade, Rate, Music, Hero, Props };

struct FCutsceneKey
{
    double Time = 0;
    FVector Eye = FVector::ZeroVector; // (前, 右, 上)，相对锚点
    FVector Look = FVector::ZeroVector;
    double Fov = 50;
};

struct FCutsceneShot
{
    double Start = 0;
    ECutsceneAnchor Anchor = ECutsceneAnchor::Chest;
    int Spot = 0;
    FVector Fixed = FVector::ZeroVector;
    double Yaw = 0;   // 坐标架朝向（度）；负值沿用主角朝向
    bool Arc = true;  // 关键帧之间绕锚点走圆弧
    double Blend = 0; // 与上一镜头平滑过渡的秒数，0 为硬切
    bool Ground = false; // 固定锚点的 Z 取该处地面高度，机位与注视点的高度都相对地面
    TArray<FCutsceneKey> Keys;
};

struct FCutsceneCaption
{
    double Start = 0, End = 0;
    const TCHAR *Speaker = nullptr;
    const TCHAR *Text = nullptr;
};

// Arg 的含义随动作而定：Fade 的 C 是可选的淡变颜色，Rate 的 A/B 是目标速率与过渡秒数。
struct FCutsceneAction
{
    double Time = 0;
    ECutsceneAction Kind = ECutsceneAction::Note;
    int Arg = 0;
    double A = 0, B = 0, C = 0;
};

// 片头字幕卡：黑场上的一行大字与一行小字，各自淡入淡出。
struct FCutsceneTitle
{
    double Start = 0, End = 0;
    const TCHAR *Line = nullptr;
    const TCHAR *Sub = nullptr;
};

// 动物轨道：按时间轴给出位置与朝向，相邻两点之间的速度决定步态混合。
struct FCutsceneTrackKey
{
    double Time = 0;
    FVector2D At = FVector2D::ZeroVector;
    double Yaw = 0;
    double Hop = 0; // 抵达本关键点的那一段路抛物线跳起的高度（厘米）
};
struct FCutsceneTrack
{
    int Animal = 0;
    double Pace = 57.; // 该动物步态混合到 100% 时的速度（厘米每秒）
    double From = 0.;  // 这只动物在过场里登场的时刻，之前不出镜
    TArray<FCutsceneTrackKey> Keys;
};

struct FCutscene
{
    const TCHAR *Name = nullptr;
    double Length = 0;
    double FadeStart = 1;
    uint32 FadeColor = 0x1a1714;
    bool Letterbox = false; // 2.39 遮幅，字幕压在下方黑边里
    TArray<FCutsceneShot> Shots;
    TArray<FCutsceneCaption> Captions;
    TArray<FCutsceneTitle> Titles;
    TArray<FCutsceneAction> Actions;
    TArray<FCutsceneTrack> Tracks;
};

enum class ECutscene : uint8 { Opening, Landing, ChapterEnd, Ending, Prologue };
const FCutscene &Cutscene(ECutscene id);
