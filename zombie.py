from pico2d import *
import common
import random
import math
import game_framework
import game_world
from behavior_tree import BehaviorTree, Action, Sequence, Condition, Selector

# zombie Run Speed
PIXEL_PER_METER = (10.0 / 0.3)  # 10 pixel 30 cm
RUN_SPEED_KMPH = 10.0  # Km / Hour
RUN_SPEED_MPM = (RUN_SPEED_KMPH * 1000.0 / 60.0)
RUN_SPEED_MPS = (RUN_SPEED_MPM / 60.0)
RUN_SPEED_PPS = (RUN_SPEED_MPS * PIXEL_PER_METER)
# zombie Action Speed
TIME_PER_ACTION = 0.5
ACTION_PER_TIME = 1.0 / TIME_PER_ACTION
FRAMES_PER_ACTION = 10.0
animation_names = ['Walk', 'Idle']

class Zombie:
    images = None

    def load_images(self):
        if Zombie.images == None:
            Zombie.images = {}
            for name in animation_names:
                Zombie.images[name] = [load_image("./zombie/" + name + " (%d)" % i + ".png") for i in range(1, 11)]
            Zombie.font = load_font('ENCR10B.TTF', 40)
            Zombie.marker_image = load_image('hand_arrow.png')

    def __init__(self, x=None, y=None):
        self.x = x if x else random.randint(100, 1180)
        self.y = y if y else random.randint(100, 924)
        self.load_images()
        self.dir = 0.0      # radian 값으로 방향을 표시
        self.speed = 0.0
        self.frame = random.randint(0, 9)
        self.state = 'Idle'
        self.ball_count = 0
        self.tx, self.ty = 1000, 1000
        self.build_behavior_tree()

    def get_bb(self):
        return self.x - 50, self.y - 50, self.x + 50, self.y + 50

    def update(self):
        self.frame = (self.frame + FRAMES_PER_ACTION * ACTION_PER_TIME * game_framework.frame_time) % FRAMES_PER_ACTION
        self.bt.run()

    def draw(self):
        if math.cos(self.dir) < 0:
            Zombie.images[self.state][int(self.frame)].composite_draw(0, 'h', self.x, self.y, 100, 100)
        else:
            Zombie.images[self.state][int(self.frame)].draw(self.x, self.y, 100, 100)
        self.font.draw(self.x - 10, self.y + 60, f'{self.ball_count}', (0, 0, 255))
        Zombie.marker_image.draw(self.tx+25, self.ty-25)
        draw_rectangle(*self.get_bb())
        # 좀비의 추적 범위를 나타내는 노란색 원
        draw_circle(self.x, self.y, int(PIXEL_PER_METER) * 7, 255, 255, 0)

    def handle_event(self, event):
        pass

    def handle_collision(self, group, other):
        if group == 'zombie:ball':
            self.ball_count += 1

    def distance_less_than(self, x1, y1, x2, y2, r):
        distance2 = (x1 - x2) ** 2 + (y1 - y2) ** 2
        return distance2 < (PIXEL_PER_METER * r) ** 2

    def move_little_to(self, tx, ty):
        self.dir = math.atan2(ty - self.y, tx - self.x)
        distance = game_framework.frame_time * RUN_SPEED_PPS
        self.x += distance * math.cos(self.dir)
        self.y += distance * math.sin(self.dir)

    def move_to(self, r=0.5):
        self.state = 'Walk'
        self.move_little_to(self.tx, self.ty)
        if self.distance_less_than(self.tx, self.ty, self.x, self.y, r):
            return BehaviorTree.SUCCESS # 목적지 도착 임무 완료
        else:
            return BehaviorTree.RUNNING # 목적지 도착 임무 대기

    def set_random_location(self):
        self.tx, self.ty = random.randint(100, 1180), random.randint(100, 924)
        return BehaviorTree.SUCCESS # 랜덤 위치 설정 임무 완료

    def if_boy_nearby(self, distance):
        if self.distance_less_than(self.x, self.y, common.boy.x, common.boy.y, distance):
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.FAIL

    def move_to_boy(self, r=0.5):
        self.state = 'Walk'
        self.move_little_to(common.boy.x, common.boy.y) # 소년 방향으로 살짝 이동
        if self.distance_less_than(self.x, self.y, common.boy.x, common.boy.y, r): # 좀비가 소년에게 도착했는지 검사
            return BehaviorTree.SUCCESS # 도착함
        else:
            return BehaviorTree.RUNNING # 아직 도착하지 않음

    def opposite_move_to_boy(self):
        self.state = 'Walk'
        dx = self.x - common.boy.x
        dy = self.y - common.boy.y
        dist = math.hypot(dx, dy)
        if dist == 0:
            angle = random.random() * 2 * math.pi
            nx, ny = math.cos(angle), math.sin(angle)
        else:
            nx, ny = dx / dist, dy / dist
        away_pixels = PIXEL_PER_METER * 7
        self.tx = int(self.x + nx * away_pixels)
        self.ty = int(self.y + ny * away_pixels)
        self.tx = max(100, min(1180, self.tx))
        self.ty = max(100, min(924, self.ty))
        self.move_little_to(self.tx, self.ty)
        if self.distance_less_than(self.x, self.y, common.boy.x, common.boy.y, 7): # 좀비가 소년에게 벗어났는지 검사
            return BehaviorTree.RUNNING # 아직 벗어나지 않음
        else:
            return BehaviorTree.SUCCESS # 벗어남

    def if_more_ball_than_boy(self):
        if self.ball_count >= common.boy.ball_count:
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.FAIL

    def if_less_ball_than_boy(self):
        if self.ball_count < common.boy.ball_count:
            return BehaviorTree.SUCCESS
        else:
            return BehaviorTree.FAIL

    def build_behavior_tree(self):
        a1 = Action("소년 위치로 이동하기", self.move_to_boy)
        a2 = Action("소년 반대 위치로 이동하기", self.opposite_move_to_boy)
        a3 = Action("랜덤 위치를 설정하기", self.set_random_location)
        a4 = Action("지정 위치로 이동하기", self.move_to)

        c1 = Condition("소년보다 공이 많은가?", self.if_more_ball_than_boy)
        c2 = Condition("소년보다 공이 적은가?", self.if_less_ball_than_boy)
        c3 = Condition('소년이 근처에 있는가', self.if_boy_nearby, 7)

        chase_boy_if_more_ball = Sequence("소년보다 공이 많으면 추적", c1, a1)
        running_away_if_less_ball = Sequence("소년보다 공이 적으면 도망", c2, a2)
        chase_or_running = Selector("추적 또는 도망", chase_boy_if_more_ball, running_away_if_less_ball)
        detecting_boy_if_nearby = Sequence("소년이 근처에 있으면 감지", c3, chase_or_running)
        wander_if_far = Sequence("소년이 근처에 없으면 배회", a3, a4)
        root = detecting_or_wander = Selector("감지 또는 배회", detecting_boy_if_nearby, wander_if_far)

        self.bt = BehaviorTree(root)