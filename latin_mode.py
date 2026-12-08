from itertools import product
from collections import Counter
from itertools import combinations

class Grid(list):
    """升级版二维网格：支持 grid[a] 直接访问坐标，其中a为元组"""
    def __getitem__(self, key):
        if isinstance(key, tuple):
            return super().__getitem__(key[0])[key[1]]
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if isinstance(key, tuple):
            super().__getitem__(key[0])[key[1]] = value
        else:
            super().__setitem__(key, value)

class Square:
    def __init__(self,size:int,location:tuple,start:int):
        self.location=location
        self.value=start
        if start!=0:
            self.candidates=[start]
        else:
            self.candidates=list(range(1,size+1))

    def __repr__(self):
        return f'{self.candidates}'

def count_process(grid:list[list[Square]]):
    result=0
    for i in grid:
        for j in i:
            result+=len(j.candidates)
    return result

def fill_rc(size:int,group:list):
    for i in range(size):
        temp=[]
        for j in range(size):
            temp.append((i,j))
        group.append(temp)
    for i in range(size):
        temp=[]
        for j in range(size):
            temp.append((j,i))
        group.append(temp)

def delete_numbers(size:int,groups:list[list[tuple[int,int]]],grid:list[list[Square]]):#最基本的删数
    for g in groups:
        for r,c in g:
            if len(grid[r][c].candidates)==0:
                raise SystemError(f'({r,c})的候选数被删光了！')
            if grid[r][c].value!=0:
                for r1,c1 in g:
                    if (r,c)!=(r1,c1) and (grid[r][c].value in grid[r1][c1].candidates):
                        grid[r1][c1].candidates.remove(grid[r][c].value)


def naked_single(size:int,grid:list[list[Square]]):#唯一余数
    for r,c in product(range(size),range(size)):
        if len(grid[r][c].candidates)==1:
            grid[r][c].value=grid[r][c].candidates[0]


def hidden_single(size:int,groups:list[list[tuple[int,int]]],grid:list[list[Square]]):#排除法
    for g in groups:
        Sikuquanshu={}
        for i in range(1,size+1):
            Sikuquanshu[i]=None
        for r,c in g:
            if grid[r][c].value!=0:
                Sikuquanshu[grid[r][c].value]=False
            else:
                for can in grid[r][c].candidates:
                    if Sikuquanshu[can]==None:
                        Sikuquanshu[can]=grid[r][c]
                    else:
                        Sikuquanshu[can]=False
        for i in range(1,size+1):
            S=Sikuquanshu[i]
            if isinstance(S,Square):#清算！
                S.value=i
                S.candidates=[i]

def naked_double(size:int,groups:list[list[tuple[int,int]]],grid:list[list[Square]]):#显性数对
    for g in groups:
        can=[sorted(grid[x].candidates) for x in g]
        for index,i in enumerate(can):
            if len(i)!=2:
                continue
            for jndex,j in enumerate(can):
                if jndex>index and i==j:
                    for k in g:
                        if grid[k] not in (grid[g[index]],grid[g[jndex]]):
                            grid[k].candidates=[x for x in grid[k].candidates if x not in can[index]]
        
def hidden_double(size:int,groups:list[list[tuple[int,int]]],grid:list[list[Square]]):#万恶之源隐性数对
    for g in groups:
        owner={}
        for i in range(1,size+1):
            owner[i]=[]
        for s in g:
            S:Square=grid[s]
            for j in S.candidates:
                owner[j].append(S)
        for numbers in combinations(range(1, size + 1), 2):
            if len(owner[numbers[0]])==2 and owner[numbers[0]]==owner[numbers[1]]:
                for S in owner[numbers[0]]:
                    S.candidates=list(numbers)

def digui(unknown:list[Square],zong:set[int],poss: list[set],index):
    cans=set(unknown[index].candidates) & zong
    if index==len(unknown)-1:
        if cans==set():
            return False
        poss[index].add(list(cans)[0])
        return True
    else:
        if cans==set():
            return False
        thiscan=False
        for can in cans:
            zong1=zong.copy()
            zong1.remove(can)
            iscan=digui(unknown,zong1,poss,index+1)
            if iscan:
                poss[index].add(can)
                thiscan=True
        return thiscan



def cheat(size:int,groups:list[list[tuple[int,int]]],grid:list[list[Square]]):#请输入文本
    delete_numbers(size, groups, grid)#先删数保证没有隐藏问题
    for g in groups:
        #这里最大的规模达到16，但10!以上跑不动，故程序最多接受9!左右的工作量；先统计工作量
        unknown:list[Square]=[]
        work=1
        zong=set()
        for location in g:
            if grid[location].value==0:
                unknown.append(grid[location])
                zong.update(grid[location].candidates)
        unknown.sort(key=lambda S: len(S.candidates))
        #计算工作量
        for index,S in enumerate(unknown):
            work*=min(len(S.candidates),len(unknown)-index)
        if 1<work<=10**5:#否则工作量过大了
            poss=[set() for _ in range(len(unknown))]
            normal=digui(unknown,zong,poss,0)
            if not normal:
                raise UserWarning('未知错误')
            for index,S in enumerate(unknown):
                if poss[index]!=set(S.candidates):
                    S.candidates=sorted(list(poss[index]))




# 这里的第一次@装饰器由AI指导生成，但下一次呢
def auto_loop(step_func):
    def wrapper(size, groups, grid, *args, **kwargs):
        now = count_process(grid)
        last = now + 1
        print(f"开局总候选数: {now}")

        while last > now:
            last = now
            # 1. 通用拉丁方阵三板斧（自动免费送！）
            delete_numbers(size, groups, grid)
            naked_single(size, grid)
            hidden_single(size, groups, grid)

            # 2. 执行各谜题自己的专属规则（比如杀手笼子、不等号、三明治）
            step_func(size, groups, grid, *args, **kwargs)

            now = count_process(grid)
            print(now)

    return wrapper


if __name__=='__main__':
    print('这才是正确使用__main__的场景！而不是像AI一样写个Helloworld都要来这样一句！')