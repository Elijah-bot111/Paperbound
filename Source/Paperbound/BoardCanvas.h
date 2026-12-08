#pragma once
#include "CoreMinimal.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Widgets/SLeafWidget.h"

// 所有绘制与点击共用这一套设计坐标，窗口缩放和上下留边都不会移动热区。
inline FGeometry BoardGeometry(const FGeometry &box)
{
    const FVector2f design(1100, 618.75f);
    const FVector2f size(box.GetLocalSize());
    const float scale = FMath::Max(.001f, FMath::Min(size.X / design.X, size.Y / design.Y));
    return box.MakeChild(design, FSlateLayoutTransform(scale, (size - design * scale) * .5f));
}
// 按左闭右开区间判断点是否落在控件内，避免相邻按钮重复响应。
inline bool Inside(FVector2f p, float x, float y, float w, float h)
{
    return p.X >= x && p.Y >= y && p.X < x + w && p.Y < y + h;
}
struct BoardCanvas
{
    FGeometry G;
    FSlateWindowElementList &Out;
    int Layer;
    const FSlateBrush *White = FCoreStyle::Get().GetBrush("WhiteBrush");
    // 将美术色值转换为 Slate 使用的线性颜色。
    FLinearColor Color(uint32 rgb) const
    {
        return FLinearColor(FColor(uint8(rgb >> 16), uint8(rgb >> 8), uint8(rgb), 255));
    }
    // 按设计坐标绘制面板、色条和进度条，跳过零面积图形。
    void Box(float x, float y, float w, float h, uint32 color)
    {
        if (w <= 0 || h <= 0)
            return;
        FSlateDrawElement::MakeBox(Out, ++Layer,
                                   G.ToPaintGeometry(FVector2f(w, h), FSlateLayoutTransform(FVector2f(x, y))),
                                   White, ESlateDrawEffect::None, Color(color));
    }
    // 使用带抗锯齿的线段绘制边框与细节。
    void Line(FVector2f a, FVector2f b, uint32 color, float width = 1)
    {
        FSlateDrawElement::MakeLines(Out, ++Layer, G.ToPaintGeometry(), TArray<FVector2f>{a, b},
                                     ESlateDrawEffect::None, Color(color), true, width);
    }
    // 只接收凸多边形；书签和纸页的折角由顶点绘成。
    void Poly(const TArray<FVector2f> &pts, uint32 rgb)
    {
        if (pts.Num() < 3)
            return;
        const FColor col(uint8(rgb >> 16), uint8(rgb >> 8), uint8(rgb), 255);
        TArray<FSlateVertex> vertices;
        TArray<SlateIndex> indices;
        for (auto p : pts)
            vertices.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(G.GetAccumulatedRenderTransform(),
                                                                            p, FVector2f(.5f, .5f), col));
        for (int i = 1; i + 1 < pts.Num(); ++i)
        {
            indices.Add(0);
            indices.Add(i);
            indices.Add(i + 1);
        }
        const auto handle =
            FSlateApplication::Get().GetRenderer()->GetResourceHandle(*White, FVector2f(1, 1), 1.f);
        FSlateDrawElement::MakeCustomVerts(Out, ++Layer, handle, vertices, indices, nullptr, 0, 0);
    }
    // 用规则多边形绘制圆形标记。
    void Disc(float x, float y, float r, uint32 col)
    {
        TArray<FVector2f> pts;
        for (int i = 0; i < 32; ++i)
        {
            const float a = 2 * PI * i / 32;
            pts.Emplace(x + r * FMath::Cos(a), y + r * FMath::Sin(a));
        }
        Poly(pts, col);
    }
    // 段落换行和逐行绘字共用同一份字体与屏幕倍率，包含中文字体回退和 DPI 取整。
    static FSlateFontInfo Font(int size, bool latin=false)
    {
        static const TSharedPtr<const FCompositeFont> cjk = MakeShared<FCompositeFont>(
            FName(TEXT("Regular")), FPaths::ProjectContentDir() / TEXT("Slate/Fonts/LXGWWenKai-Regular.ttf"),
            EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
        return latin ? FCoreStyle::GetDefaultFontStyle("Bold", size) : FSlateFontInfo(cjk, size);
    }
    FVector2f Measure(FStringView text, const FSlateFontInfo& font) const
    {
        const float scale=G.GetAccumulatedLayoutTransform().GetScale();
        return FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(text,font,scale))/scale;
    }
    // 按实际字体度量对齐中文标签与英文编号。
    void Text(float x, float cy, const FString &str, int size, uint32 col, bool centered = false,
              bool latin = false, float opacity = 1.f, int outline = 0)
    {
        FSlateFontInfo f=Font(size,latin);
        if (outline > 0)
        {
            f.OutlineSettings.OutlineSize = outline;
            f.OutlineSettings.OutlineColor = FLinearColor(FColor(49, 39, 33, 229));
        }
        const FVector2f extent = Measure(str, f);
        const FVector2f pos(x - (centered ? extent.X * .5f : 0), cy - extent.Y * .5f);
        FLinearColor ink=Color(col);ink.A=opacity;
        FSlateDrawElement::MakeText(
            Out, ++Layer, G.ToPaintGeometry(FVector2f(extent) + FVector2f(3, 3), FSlateLayoutTransform(pos)),
            str, f, ESlateDrawEffect::None, ink);
    }
};
