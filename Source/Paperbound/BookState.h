#pragma once
#include <algorithm>
#include <array>
#include <cmath>

// 书页编号 0 是阁楼，1 至 3 是可自由选择的童话。
struct BookState
{
    std::array<int, 3> stage{}, inscription{}, visited{}, branch{}, coda{};
    static constexpr int Fled=4, HomeConcert=15, FinaleReady=16;
    int journey=0;
    int scene = 0, ending = 0;
    bool OnJourney() const
    {
        return scene==1 && journey<FinaleReady &&
               ((stage[0]==2 && !coda[0]) || stage[0]==3);
    }
    int CompleteCount() const
    {
        return int(stage[0] == 3) + int(stage[1] == 3) + int(stage[2] == 3);
    }
    // 已写的书页可以重访，离开一页不会擦除另外两页的进度。
    bool Visit(int page)
    {
        if (page < 0 || page > 1)
            return false;
        scene = page;
        return true;
    }
    int Stage() const
    {
        return scene ? stage[scene - 1] : 0;
    }
    // 前两处调查可自由调换顺序。末处的回响只在确定选择后解锁。
    bool CanReadClue(int clue) const
    {
        return scene==1 && Stage()>=1 && clue>=0 && clue<3 &&
               (clue!=2 || branch[scene-1]!=0);
    }
    bool ReadClue(int clue)
    {
        if(!CanReadClue(clue))return false;
        visited[scene-1]|=1<<clue;
        return true;
    }
    bool NeedsBranch() const
    {
        return scene && Stage()>=1 && (visited[scene-1]&3)==3 && !branch[scene-1];
    }
    bool TakeBranch(int id)
    {
        if(!NeedsBranch() || id<1 || id>2)return false;
        branch[scene-1]=id;
        return true;
    }
    bool FinishStep(int expected, int choice = 0)
    {
        // 只有不来梅的乐师这一页推进章节进度；强盗屋是这一页里的第二幕。
        if (scene != 1 || expected < 0 || expected > 2 || Stage() != expected)
            return false;
        if(expected==1 && visited[scene-1]!=7)return false;
        if (expected == 2)
        {
            if (!coda[scene-1] || (choice != 1 && choice != 2))
                return false;
            inscription[scene - 1] = choice;
        }
        ++stage[scene - 1];
        return true;
    }
    bool Bind(int choice)
    {
        if (ending || CompleteCount() != 1 || (choice != 1 && choice != 2))
            return false;
        ending = choice;
        return true;
    }
    // 读档时逐页验证，避免损坏的索引或笔记跳过尚未完成的剧情。
    void Validate()
    {
        for (int i = 0; i < 3; ++i)
        {
            if (stage[i] < 0 || stage[i] > 3)
                stage[i] = 0;
            if (stage[i] == 3 && inscription[i] != 1 && inscription[i] != 2)
                stage[i] = 2;
            if (stage[i] != 3)
                inscription[i] = 0;
            if(stage[i]==0 || visited[i]<0 || visited[i]>7)visited[i]=0;
            if((visited[i]&3)!=3 || branch[i]<0 || branch[i]>2)branch[i]=0;
            if(!branch[i])visited[i]&=3;
            if(stage[i]<2 || coda[i]<0 || coda[i]>3)coda[i]=0;
            if(stage[i]==3 && !coda[i]){stage[i]=2;inscription[i]=0;}
        }
        if(stage[0]<2 || journey<0 || journey>FinaleReady)journey=0;
        if(coda[0] && stage[0]==2)journey=FinaleReady;
        // 鞋匠铺与星空两页已删除：旧存档里这两页的进度作废，只保留不来梅这一页。
        stage[1]=stage[2]=0;inscription[1]=inscription[2]=0;visited[1]=visited[2]=0;
        branch[1]=branch[2]=0;coda[1]=coda[2]=0;
        if (scene < 0 || scene > 1)
            scene = 0;
        if (ending < 0 || ending > 2 || CompleteCount() != 1)
            ending = 0;
    }
};

// 三个小游戏共用进度，缝线和星路在画面上按各自的空间布局呈现。
struct PagePuzzle
{
    int progress = 0;
    static constexpr int Length(int page)
    {
        return page == 3 ? 3 : 4;
    }
    static constexpr int Expected(int page, int beat)
    {
        constexpr int notes[4] = {0, 2, 3, 1}, stitches[4] = {0, 2, 1, 3}, stars[3] = {2, 0, 1};
        return page == 1 ? notes[beat] : page == 2 ? stitches[beat] : stars[beat];
    }
    bool Try(int page, int token)
    {
        if (page < 1 || page > 3 || progress >= Length(page) || token != Expected(page, progress))
            return false;
        ++progress;
        return true;
    }
};
