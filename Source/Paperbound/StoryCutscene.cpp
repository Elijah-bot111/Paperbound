#include "StoryCutscene.h"

namespace
{
// 机位与注视点都写成 (前, 右, 上) 相对锚点的偏移，坐标架由镜头朝向决定。
FCutsceneKey Key(double time, FVector eye, FVector look, double fov)
{
    FCutsceneKey k;
    k.Time = time; k.Eye = eye; k.Look = look; k.Fov = fov;
    return k;
}
FCutsceneShot Shot(double start, ECutsceneAnchor anchor, double yaw, bool arc, double blend,
                   std::initializer_list<FCutsceneKey> keys)
{
    FCutsceneShot s;
    s.Start = start; s.Anchor = anchor; s.Yaw = yaw; s.Arc = arc; s.Blend = blend; s.Keys = keys;
    return s;
}
FCutsceneShot Fixed(double start, FVector point, double yaw, bool arc, double blend,
                    std::initializer_list<FCutsceneKey> keys)
{
    FCutsceneShot s = Shot(start, ECutsceneAnchor::Fixed, yaw, arc, blend, keys);
    s.Fixed = point;
    return s;
}
FCutsceneShot Spot(double start, int spot, double yaw, bool arc, double blend,
                   std::initializer_list<FCutsceneKey> keys)
{
    FCutsceneShot s = Shot(start, ECutsceneAnchor::Spot, yaw, arc, blend, keys);
    s.Spot = spot;
    return s;
}
FCutsceneCaption Cap(double start, double end, const TCHAR *speaker, const TCHAR *text)
{
    FCutsceneCaption c;
    c.Start = start; c.End = end; c.Speaker = speaker; c.Text = text;
    return c;
}
FCutsceneAction Act(double time, ECutsceneAction kind, int arg = 0, double a = 0, double b = 0, double c = 0)
{
    FCutsceneAction x;
    x.Time = time; x.Kind = kind; x.Arg = arg; x.A = a; x.B = b; x.C = c;
    return x;
}
FCutsceneTitle Card(double start, double end, const TCHAR *line, const TCHAR *sub)
{
    FCutsceneTitle t;
    t.Start = start; t.End = end; t.Line = line; t.Sub = sub;
    return t;
}
FCutsceneTrackKey Step(double time, double x, double y, double yaw)
{
    FCutsceneTrackKey k;
    k.Time = time; k.At = FVector2D(x, y); k.Yaw = yaw;
    return k;
}
FCutsceneTrack Track(int animal, double pace, double from, std::initializer_list<FCutsceneTrackKey> keys)
{
    FCutsceneTrack t;
    t.Animal = animal; t.Pace = pace; t.From = from; t.Keys = keys;
    return t;
}
// 固定锚点落在地面：机位与注视点的高度都相对该处地面。
FCutsceneShot Ground(double start, FVector point, double yaw, bool arc, double blend,
                     std::initializer_list<FCutsceneKey> keys)
{
    FCutsceneShot s = Fixed(start, point, yaw, arc, blend, keys);
    s.Ground = true;
    return s;
}
// 抵达这一关键点的那一段带抛物线跳起。
FCutsceneTrackKey Leap(double time, double x, double y, double yaw, double hop)
{
    FCutsceneTrackKey k = Step(time, x, y, yaw);
    k.Hop = hop;
    return k;
}

// 开场：雨刚停，阁楼里摊着祖母没写完的书。
FCutscene Opening()
{
    FCutscene c;
    c.Name = TEXT("开场");
    c.Length = 13.4;
    c.FadeStart = 1.;
    c.Shots = {
        Fixed(0., FVector(76, 4, 62), 0., true, 0.,
              {Key(0., FVector(-470, -250, 170), FVector(0, 0, 10), 58),
               Key(4.4, FVector(-330, -180, 120), FVector(0, 0, 8), 52)}),
        Shot(4.4, ECutsceneAnchor::Chest, 0., true, .9,
             {Key(0., FVector(-150, 130, 45), FVector(30, 0, 10), 52),
              Key(4.0, FVector(-110, 105, 35), FVector(30, 0, 8), 47)}),
        Shot(8.4, ECutsceneAnchor::Page, 0., true, .9,
             {Key(0., FVector(-95, 55, 70), FVector(0, 0, 0), 46),
              Key(4.6, FVector(-52, 28, 46), FVector(0, 0, 0), 38)})};
    c.Captions = {
        Cap(.9, 3.2, TEXT("旁白"), TEXT("雨刚停。")),
        Cap(3.4, 6.2, TEXT("旁白"), TEXT("桌上摊着祖母那本没有写完的故事书。")),
        Cap(6.4, 8.6, TEXT("阿禾"), TEXT("祖母读故事的时候，总会在奇怪的地方停下来。")),
        Cap(8.8, 10.8, TEXT("阿禾"), TEXT("“听，这里还有一个人想说话。”她会这样告诉我。")),
        Cap(11.0, 13.0, TEXT("阿禾"), TEXT("今天，这页还空着。祖母把笔夹在了这里。"))};
    c.Actions = {
        Act(0., ECutsceneAction::Fade, 0, 0., 1.2),
        Act(.3, ECutsceneAction::WalkTo, 1),
        Act(2.7, ECutsceneAction::Face, 1),
        Act(8.4, ECutsceneAction::Note, 0, 392., .12, .5)};
    return c;
}

// 翻页入岛：镜头推进书页，纸白之后落到磨坊岛的傍晚。
FCutscene Landing()
{
    FCutscene c;
    c.Name = TEXT("翻页入岛");
    c.Length = 9.2;
    c.FadeStart = 0.;
    c.FadeColor = 0xf7eddb;
    c.Shots = {
        Shot(0., ECutsceneAnchor::Page, 0., false, 0.,
             {Key(0., FVector(-150, 70, 100), FVector(0, 0, 0), 52),
              Key(2.6, FVector(-36, 16, 40), FVector(0, 0, 0), 38)}),
        Shot(2.6, ECutsceneAnchor::Chest, 0., false, 0.,
             {Key(0., FVector(-700, -160, 520), FVector(460, 0, -40), 62),
              Key(3.8, FVector(-400, -100, 280), FVector(360, 0, -40), 58)}),
        Shot(6.4, ECutsceneAnchor::Chest, 0., true, 1.2,
             {Key(0., FVector(-330, 70, 150), FVector(120, 0, -10), 56),
              Key(2.8, FVector(-300, 45, 125), FVector(120, 0, -10), 52)})};
    c.Captions = {
        Cap(3.2, 6.2, TEXT("旁白"), TEXT("天要黑了。公鸡从树梢望见林子深处有一点灯火。")),
        Cap(6.6, 8.8, TEXT("旁白"), TEXT("老驴把耳朵侧过来，听见你脚边草叶沙沙作响。"))};
    c.Actions = {
        Act(1.7, ECutsceneAction::Fade, 0, 1., .85),
        Act(2.6, ECutsceneAction::Scene, 1),
        Act(2.7, ECutsceneAction::Fade, 0, 0., 1.0)};
    return c;
}

// 章节收尾：最后一个音停下，院门从里面打开，老驴竖起耳朵。
FCutscene ChapterEnd()
{
    FCutscene c;
    c.Name = TEXT("章节收尾");
    c.Length = 11.6;
    c.FadeStart = 1.;
    c.Shots = {
        // 退远一点并压低注视点：阿禾的帽顶与猎犬的脸都要落在字幕条上方。
        Shot(0., ECutsceneAnchor::Chest, 0., true, .6,
             {Key(0., FVector(-175, 185, 72), FVector(30, 0, -26), 52),
              Key(3.4, FVector(-150, 160, 62), FVector(30, 0, -24), 50)}),
        // 院门镜头用固定锚点：门闩会随门扇转动，挂在门闩上机位会跟着甩开。
        Fixed(3.4, FVector(0., 205., 60.), 90., true, .8,
              {Key(0., FVector(-150, -20, 55), FVector(5, 10, 8), 50),
               Key(3.8, FVector(-235, -20, 80), FVector(12, 16, 6), 56)}),
        // 老驴的标记点在地面上方 137，机位要压低并对准头颈，驴头才不会被字幕条挡住。
        Spot(7.2, 0, 90., true, .8,
             {Key(0., FVector(-310, -192, -17), FVector(-34, 1, -64), 42),
              Key(4.0, FVector(-278, -171, -22), FVector(-34, 1, -62), 42)})};
    c.Captions = {
        Cap(.6, 3.0, TEXT("旁白"), TEXT("最后一个音停下来。")),
        Cap(3.9, 6.9, TEXT("旁白"), TEXT("猫睁开一只眼，爪子在木板上轻轻打了两拍。")),
        Cap(7.6, 9.4, TEXT("猫"), TEXT("刚才公鸡收尾的那一声，再来一遍。")),
        Cap(9.6, 11.4, TEXT("阿禾"), TEXT("老驴竖起耳朵。原来猫一直在听。"))};
    c.Actions = {
        Act(0., ECutsceneAction::Fade, 0, 0., .6),
        Act(.4, ECutsceneAction::Note, 0, 329.63, .18, .5),
        Act(3.9, ECutsceneAction::Note, 0, 660., .16, .12)};
    return c;
}

// 结局合书：书页翻回，镜头从书桌上退开，阁楼重新安静下来。
FCutscene Ending()
{
    FCutscene c;
    c.Name = TEXT("结局合书");
    c.Length = 10.6;
    c.FadeStart = 1.;
    c.Shots = {
        Shot(0., ECutsceneAnchor::Chest, 0., true, 0.,
             {Key(0., FVector(-180, 125, 85), FVector(30, 0, -15), 55),
              Key(2.8, FVector(-148, 98, 75), FVector(25, 0, -15), 50)}),
        Shot(2.8, ECutsceneAnchor::Page, 0., true, .5,
             {Key(0., FVector(-85, 65, 63), FVector(0, 0, 3), 47),
              Key(1.95, FVector(-72, 55, 58), FVector(0, 0, 2), 46)}),
        Fixed(4.8, FVector(76, 4, 62), 0., true, 1.0,
              {Key(0., FVector(-170, -100, 95), FVector(0, 0, 10), 50),
               Key(5.0, FVector(-400, -210, 235), FVector(20, -40, 45), 60)}),
        Fixed(8.6, FVector(76, 4, 62), 0., true, .6,
              {Key(0., FVector(-420, -220, 245), FVector(20, -40, 45), 61),
               Key(2.0, FVector(-430, -225, 250), FVector(20, -40, 45), 62)})};
    c.Captions = {
        Cap(1.0, 3.8, TEXT("旁白"), TEXT("{ending}")),
        Cap(4.2, 7.8, TEXT("旁白"), TEXT("书页那头，有人应了。"))};
    c.Actions = {
        Act(0., ECutsceneAction::Fade, 0, 0., .8),
        Act(0., ECutsceneAction::WalkTo,1),
        Act(2.8, ECutsceneAction::PageClose),
        Act(8.8, ECutsceneAction::Fade, 0, 1., 1.4)};
    return c;
}
// 前传：黑场、遮幅与字幕卡开场，讲四位乐师怎样被丢下、怎样走到一起。
// 岛上的坐标即世界坐标；动物轨道把人、狗、猫、鸡从西边的大路带到院门外各自的固定位置。
FCutscene Prologue()
{
    FCutscene c;
    c.Name = TEXT("前传");
    c.Length = 121.5;
    c.FadeStart = 1.;
    c.FadeColor = 0x000000;
    c.Letterbox = true;
    c.Shots = {
        // 阁楼里的书页先推近；黑场之后才是故事本身。
        Shot(0., ECutsceneAnchor::Page, 0., false, 0.,
             {Key(0., FVector(-150, 70, 100), FVector(0, 0, 0), 52),
              Key(2.4, FVector(-36, 16, 40), FVector(0, 0, 0), 38)}),
        // 旧车：路旁卸了套的车、灯柱与路牌，老驴已经不在辕下。
        Ground(7., FVector(-1010., 170., 0.), 0., false, 0.,
               {Key(0., FVector(-80, -330, 60), FVector(-28, -35, 55), 50),
                Key(8., FVector(-70, -300, 52), FVector(-28, -35, 55), 46)}),
        // 老驴：从它身后望向东边亮着灯的磨坊，它背对着那辆旧车。
        Ground(15., FVector(-840., 60., 0.), 0., false, 0.,
               {Key(0., FVector(-470, -125, 62), FVector(140, -102, 62), 50),
                Key(9., FVector(-440, -118, 56), FVector(140, -102, 60), 47)}),
        // 老驴回头：西南侧的低机位，驴在左、车在右，驴头朝着车。
        Ground(24., FVector(-934., 139., 0.), 0., false, 0.,
               {Key(0., FVector(-156, -299, 60), FVector(0, 0, 55), 50),
                Key(14., FVector(-130, -250, 50), FVector(10, 0, 55), 46)}),
        // 镜头从路北看向两条路肩。会合后画面中心落在两张脸之间，背后的树干让出猎犬轮廓。
        Ground(38., FVector(-690., -90., 0.), 0., false, 0.,
               {Key(0., FVector(350, 200, 85), FVector(14, -24, 42), 59),
                Key(12., FVector(327, 240, 96), FVector(-9, 0, 51), 55),
                Key(20., FVector(309, 226, 91), FVector(-9, 0, 51), 53)}),
        // 猫：越过猫的肩头看大路，老驴与猎犬从西边走来。机位退到路北，猫在左前景。
        Ground(58., FVector(-560., -20., 0.), 0., false, 0.,
               {Key(0., FVector(330, 260, 70), FVector(145, 24, 30), 55),
                Key(20., FVector(310, 245, 64), FVector(145, 24, 30), 53)}),
        // 公鸡：南侧机位，公鸡在左，三位伙伴从右侧走来。
        Ground(78., FVector(-150., -100., 0.), 0., false, 0.,
               {Key(0., FVector(-10, -370, 60), FVector(0, 0, 45), 55),
                Key(20., FVector(-10, -345, 56), FVector(0, 0, 45), 53)}),
        // 四位伙伴各自走向自己的位置，镜头升起，望向远处亮着灯的磨坊。
        Ground(98., FVector(-900., -60., 0.), 0., false, 1.5,
               {Key(0., FVector(0, 0, 120), FVector(1500, 80, 110), 52),
                Key(12., FVector(80, 20, 190), FVector(1500, 80, 150), 48)}),
        // 收束：镜头落回阿禾身后，磨坊的灯就在四位伙伴前面。
        Shot(110., ECutsceneAnchor::Chest, 0., true, 1.2,
             {Key(0., FVector(-330, 60, 95), FVector(700, 0, 5), 60),
              Key(11.5, FVector(-290, 45, 80), FVector(700, 0, 5), 56)})};
    c.Titles = {Card(3.2, 7.2, TEXT("不来梅的音乐家"), TEXT("被抛弃之前"))};
    c.Captions = {
        Cap(7.5, 11., TEXT("旁白"), TEXT("磨坊的门槛中间，有一道比两头更深的凹痕。")),
        Cap(11.3, 15., TEXT("老驴"), TEXT("我头一回驮麦子，磨坊主还得踩着那门槛，才够得着给我解袋。")),
        Cap(15.4, 19.4, TEXT("老驴"), TEXT("四十年。后来他一伸手就够着了，我却得把一袋麦子分两趟驮。")),
        Cap(19.8, 24., TEXT("旁白"), TEXT("那晚，主人在门里算草料钱，又问了一句皮匠明早来不来。")),
        Cap(24.4, 29.4, TEXT("老驴"), TEXT("我在外头站了一会儿。想等他叫声老伙计。")),
        Cap(29.8, 33.5, TEXT("老驴"), TEXT("等来的只有拨算盘的响声。")),
        Cap(34., 37.8, TEXT("旁白"), TEXT("它松开缰绳，沿着自己闭着眼也认得的路，第一次空着背走了。")),
        Cap(38.3, 42.6, TEXT("猎犬"), TEXT("嘘。别吹口哨。我一听见，还是会往回跑。")),
        Cap(43., 47.6, TEXT("猎犬"), TEXT("以前他打猎冻得手发抖，就把手塞在我脖子底下暖。")),
        Cap(48., 52.5, TEXT("猎犬"), TEXT("昨天他说，天亮领我进林子。连平常装兔子的袋也没拿。")),
        Cap(53., 57.7, TEXT("老驴"), TEXT("那你跟我走。去不来梅。你那条尾巴敲起车板来，正像一面鼓。")),
        Cap(58.3, 62.6, TEXT("猫"), TEXT("你俩小点声。我才从后窗出来，灶灰还没从爪子上舔干净。")),
        Cap(63., 67.7, TEXT("猫"), TEXT("从前灶上的鱼归我。如今牙松了，连鱼刺也挑不动。")),
        Cap(68.1, 72.7, TEXT("猫"), TEXT("她灌满一桶水，把装我的旧口袋也拿出来了。我可没等她系绳。")),
        Cap(73.1, 77.7, TEXT("猎犬"), TEXT("你在夜里哼的那支曲，我隔着两家院子都听过。给我们唱一遍？")),
        Cap(78.4, 82.5, TEXT("公鸡"), TEXT("喔——！趁还有今晚，我要把明早那一声也先叫了！")),
        Cap(83., 87.5, TEXT("公鸡"), TEXT("礼拜天要来客人。她一边给我添谷子，一边量汤锅的口。")),
        Cap(88., 92.5, TEXT("猫"), TEXT("下来吧。我们这支乐队，恰好少个觉得自己嗓门最好听的。")),
        Cap(93., 97.5, TEXT("公鸡"), TEXT("这话我爱听。到了不来梅，我领头唱！")),
        Cap(98.3, 103., TEXT("旁白"), TEXT("猎犬把尾巴往地上一拍，猫接了半句，公鸡抢了拍子。")),
        Cap(103.4, 109.5, TEXT("老驴"), TEXT("慢点。我的后腿没那么快。再来一次，这回咱们等齐了再开口。")),
        Cap(110.4, 114.5, TEXT("旁白"), TEXT("入夜，它们还在城外。树梢那边，有点光一闪，又被枝叶挡住。")),
        Cap(115., 119.3, TEXT("公鸡"), TEXT("我从高处认得灯。阿禾，跟我们来看看。"))};
    c.Actions = {
        Act(0., ECutsceneAction::Fade, 0, 0., 1.0),
        Act(2.1, ECutsceneAction::Fade, 0, 1., .5),
        Act(2.4, ECutsceneAction::Scene, 1),
        Act(2.6, ECutsceneAction::Props, 1),
        Act(2.6, ECutsceneAction::Hero, 1),
        Act(2.6, ECutsceneAction::Music, 0),
        Act(7., ECutsceneAction::Fade, 0, 0., 1.8),
        Act(8., ECutsceneAction::Music, 2),
        Act(110., ECutsceneAction::Hero, 0),
        Act(119.8, ECutsceneAction::Fade, 0, 1., 1.4)};
    c.Tracks = {
        // 老驴：先背对着旧车站定，再回头望它一眼，然后走上大路，依次接上三位伙伴。
        Track(0, 57., 0.,
              {Step(7., -840, 60, -20), Step(28.64, -840, 60, -20),
               Step(29.58, -818, 78, 45), Step(30.29, -826, 104, 120), Step(31., -858, 108, 158),
               Step(44.21, -858, 108, 158),
               Step(44.8, -838, 122, 90), Step(45.27, -820, 112, 20), Step(45.62, -800, 96, -25),
               Step(46.8, -782, 58, -62), Step(47.98, -760, 18, -60), Step(49.16, -744, -10, -58),
               Step(50.11, -730, -35, -70), Step(61.91, -730, -35, -70),
               Step(62.86, -702, -40, -12), Step(64.27, -652, -42, -5), Step(65.69, -594, -38, -4),
               Step(67.11, -528, -32, -4), Step(68.29, -470, -28, -6), Step(83.85, -470, -28, -6),
               Step(85.27, -405, -30, -3), Step(86.68, -340, -36, -4), Step(88.1, -270, -42, -4),
               Step(89.52, -200, -45, -4), Step(95.82, -200, -45, -10),
               Step(97.95, -140, -42, -3), Step(100.07, -75, -38, -2), Step(102.2, -15, -15, 35),
               Step(104.32, 35, 60, 62), Step(106.44, 70, 130, 70), Step(107.86, 96, 152, 20),
               Step(109.04, 87, 124, -107), Step(110., 87, 124, -92)}),
        // 猎犬先在南路肩等候，交谈后沿自己的路肩跟上，到岔道才自然靠拢。
        Track(1, 54., 38.,
              {Step(38., -638, -105, 123), Step(61.21, -638, -105, 123),
               Step(61.91, -631, -109, -35), Step(62.62, -619, -109, 0),
               Step(64.04, -592, -110, 6), Step(65.45, -560, -111, 8), Step(66.87, -537, -114, 8),
               Step(68.29, -520, -119, 8), Step(85.2, -520, -119, 8),
               Step(86.85, -468, -129, 0), Step(88.5, -400, -131, -2), Step(90.15, -330, -128, 3),
               Step(91.33, -290, -126, 3), Step(96.29, -290, -126, 3),
               Step(99.12, -180, -130, -3), Step(101.24, -105, -137, -6), Step(103.37, -30, -145, -6),
               Step(105.49, 50, -159, -12), Step(107.14, 98, -188, -36), Step(108.56, 57, -187, 175),
               Step(109.76, 57, -187, 130)}),
        // 猫：等两位伙伴走过才起身，沿着路北的草地同行，最后跳过篱笆回到院子里。
        Track(3, 29., 58.,
              {Step(58., -400, 110, 180), Step(87.26, -400, 110, 180),
               Step(88.44, -390, 104, -30), Step(91.98, -300, 90, -8), Step(95.76, -205, 100, 10),
               Step(98.59, -165, 148, 60), Step(100., -150, 185, 78),
               Leap(101.66, -150, 262, 88, 115), Step(103.54, -110, 272, 170),
               Step(104.96, -100, 275, -124)}),
        // 公鸡：最后加入，走得最慢。
        Track(2, 29., 78.,
              {Step(78., -60, -150, 180), Step(96.25, -60, -150, 180),
               Step(97.2, -48, -160, -40), Step(99.79, 0, -178, -22), Step(102.62, 62, -216, -32),
               Step(104.98, 104, -252, -20), Step(106.4, 83, -229, 131), Step(108.08, 83, -229, 105)})};
    return c;
}
} // namespace

const FCutscene &Cutscene(ECutscene id)
{
    static const FCutscene all[] = {Opening(), Landing(), ChapterEnd(), Ending(), Prologue()};
    return all[static_cast<int>(id)];
}
