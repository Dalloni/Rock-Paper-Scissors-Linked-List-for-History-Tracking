"""Neon arcade interface and input handling for the game."""

import pygame

from game import AIPlayer, Match, Player
from opponent_1 import MOVES


LABELS = {"ROCK": "ROCK", "PAPER": "PAPER", "SCISSORS": "SCISSORS"}
HANDS = {"ROCK": "✊", "PAPER": "✋", "SCISSORS": "✌"}
DETECTOR_LABELS = {
    "frequency": "frequency",
    "after_result": "response to result",
    "after_move": "after last move",
    "shift_after_result": "shift after result",
    "ngram2": "2-move sequence",
    "ngram3": "3-move sequence",
    "cycle": "cycle",
}

BG = (7, 12, 31)
PANEL = (14, 25, 54)
PANEL_HI = (21, 39, 75)
TEXT = (238, 249, 255)
MUTED = (139, 164, 193)
CYAN = (47, 239, 230)
PINK = (255, 43, 143)
GREEN = (79, 255, 173)
RED = (255, 87, 119)
GRID = (13, 35, 64)
FRAME = (55, 112, 151)


class PygameInterface:
    WIDTH = 960
    HEIGHT = 700

    def __init__(self, ai_player=None, player_name="Player"):
        pygame.init()
        self.screen = pygame.display.set_mode((self.WIDTH, self.HEIGHT))
        pygame.display.set_caption("RPS // NEON ARENA")
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.SysFont("bahnschrift", 42, bold=True)
        self.font = pygame.font.SysFont("bahnschrift", 25, bold=True)
        self.body_font = pygame.font.SysFont("consolas", 19)
        self.small_font = pygame.font.SysFont("consolas", 16)
        self.hand_font = pygame.font.SysFont("segoeuisymbol", 76)
        self.rule_hand_font = pygame.font.SysFont("segoeuisymbol", 30)
        self.state = "menu"
        self.running = True
        self.ai = ai_player if ai_player is not None else AIPlayer()
        self.player = Player(player_name)
        self.match = Match(self.player, self.ai)
        self.last_round = None
        self.buttons = []

    def text(self, value, x, y, font=None, color=TEXT, centered=False):
        surface = (font or self.font).render(str(value), True, color)
        rect = surface.get_rect(center=(x, y)) if centered else surface.get_rect(topleft=(x, y))
        self.screen.blit(surface, rect)
        return rect

    def fitted_text(self, value, center, max_width, font_name="bahnschrift", size=42,
                    min_size=20, bold=True, color=TEXT):
        """Center a heading and shrink it only when it exceeds its safe area."""
        font = pygame.font.SysFont(font_name, size, bold=bold)
        while font.size(value)[0] > max_width and size > min_size:
            size -= 1
            font = pygame.font.SysFont(font_name, size, bold=bold)
        return self.text(value, center[0], center[1], font, color, True)

    def panel(self, rect, accent=CYAN, fill=PANEL, radius=15):
        rect = pygame.Rect(rect)
        pygame.draw.rect(self.screen, fill, rect, border_radius=radius)
        pygame.draw.rect(self.screen, accent, rect, 2, border_radius=radius)
        return rect

    def button(self, label, rect, action, accent=CYAN):
        rect = pygame.Rect(rect)
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        fill = PANEL_HI if hovered else PANEL
        edge = PINK if hovered else accent
        pygame.draw.rect(self.screen, fill, rect, border_radius=12)
        pygame.draw.rect(self.screen, edge, rect, 2, border_radius=12)
        self.text(label, rect.centerx, rect.centery, self.font, TEXT, True)
        self.buttons.append((rect, action))

    def choice_card(self, move, index, rect):
        rect = pygame.Rect(rect)
        hovered = rect.collidepoint(pygame.mouse.get_pos())
        accent = PINK if move == "PAPER" else CYAN
        fill = PANEL_HI if hovered else PANEL
        pygame.draw.rect(self.screen, fill, rect, border_radius=18)
        pygame.draw.rect(self.screen, PINK if hovered else accent, rect, 2, border_radius=18)
        # Soft neon halo behind the hand glyph.
        pygame.draw.circle(self.screen, (12, 47, 73), (rect.centerx, rect.y + 91), 55)
        self.text(HANDS[move], rect.centerx, rect.y + 87, self.hand_font, accent, True)
        self.text(LABELS[move], rect.centerx, rect.y + 166, self.font, TEXT, True)
        self.text(f"[ {index} ]", rect.centerx, rect.y + 207, self.small_font, accent, True)
        self.buttons.append((rect, lambda m=move: self.play(m)))

    def background(self):
        self.screen.fill(BG)
        for x in range(0, self.WIDTH, 40):
            pygame.draw.line(self.screen, GRID, (x, 0), (x, self.HEIGHT), 1)
        for y in range(0, self.HEIGHT, 40):
            pygame.draw.line(self.screen, GRID, (0, y), (self.WIDTH, y), 1)
        pygame.draw.line(self.screen, (19, 83, 111), (0, 125), (self.WIDTH, 125), 1)
        for x, y, radius in ((35, 35, 2), (925, 48, 3), (30, 645, 2), (925, 650, 2)):
            pygame.draw.circle(self.screen, CYAN, (x, y), radius)

    def header(self, title, subtitle="R O C K   /   P A P E R   /   S C I S S O R S"):
        self.text(title, self.WIDTH // 2, 49, self.title_font, TEXT, True)
        self.text(subtitle, self.WIDTH // 2, 98, self.small_font, CYAN, True)

    def scoreboard(self):
        rect = self.panel((70, 137, 820, 68), CYAN)
        self.text(f"PLAYER  {self.match.player_wins}", rect.x + 160, rect.centery, self.font, GREEN, True)
        self.text(f"TIES  {self.match.ties}", rect.centerx, rect.centery, self.font, TEXT, True)
        self.text(f"AI  {self.match.ai_wins}", rect.right - 160, rect.centery, self.font, PINK, True)

    def new_match(self):
        self.match = Match(self.player, self.ai)
        self.last_round = None
        self.state = "game"

    def reset_learning(self):
        self.ai.reset()
        self.match = Match(self.player, self.ai)
        self.last_round = None

    def play(self, move):
        self.last_round = self.match.play_round(move)
        self.state = "result"

    def next_screen(self):
        self.state = "end" if self.match.finished else "game"

    def draw_menu(self):
        self.header("NEON ARENA", "AN AI THAT LEARNS YOUR MOVES")
        self.panel((170, 145, 620, 500), FRAME)
        self.text("✊     ✋     ✌", 480, 211, self.hand_font, CYAN, True)
        self.fitted_text("READY FOR THE CHALLENGE?", (480, 278), 580,
                         size=42, min_size=28)
        self.text("Win 3 rounds. Change your strategy", 480, 325, self.body_font, MUTED, True)
        self.text("to surprise the machine.", 480, 352, self.body_font, MUTED, True)
        self.button("PLAY", (300, 378, 360, 54), self.new_match, PINK)
        self.button("INSTRUCTIONS", (300, 445, 360, 50), lambda: self.set_state("instructions"))
        self.button("RESET LEARNING", (300, 508, 360, 50), self.reset_learning)
        self.button("EXIT", (300, 571, 360, 50), self.quit)
        self.text(f"PROFILE: {self.player.name}   ·   HISTORY: {self.ai.history.length} MOVES", 480, 670,
                  self.small_font, MUTED, True)

    def draw_instructions(self):
        self.header("HOW TO PLAY", "CONTROLS AND RULES")
        self.panel((115, 155, 730, 410), CYAN)
        rules = (("ROCK", "Rock beats Scissors", CYAN),
                 ("SCISSORS", "Scissors beats Paper", PINK),
                 ("PAPER", "Paper beats Rock", CYAN))
        for i, (move, line, color) in enumerate(rules):
            y = 198 + i * 43
            self.text(HANDS[move], 174, y, self.rule_hand_font, color, True)
            self.text(line, 210, y - self.body_font.get_height() // 2, self.body_font, color)
        lines = [
            "First player to win 3 rounds wins the match.",
            "Click a move or use the 1, 2, and 3 keys.",
            "Enter / Space continues after the result.",
            "The AI learns from previous rounds and saves your profile.",
            "Esc returns to the menu.",
        ]
        for i, line in enumerate(lines):
            self.text(line, 155, 348 + i * 43, self.body_font,
                      MUTED if i >= 3 else TEXT)
        self.button("BACK", (330, 592, 300, 52), lambda: self.set_state("menu"), PINK)

    def draw_game(self):
        self.header("CHOOSE YOUR MOVE", "THE AI CANNOT SEE YOUR MOVE UNTIL THE ROUND IS RESOLVED")
        self.scoreboard()
        for i, move in enumerate(MOVES, 1):
            self.choice_card(move, i, (78 + (i - 1) * 278, 245, 246, 238))
        self.text("Select a card or press  1  /  2  /  3", 480, 527, self.body_font, MUTED, True)
        self.text("FIRST TO 3 WINS   ·   TIES DO NOT SCORE POINTS", 480, 562,
                  self.small_font, CYAN, True)
        self.button("MENU", (390, 600, 180, 46), lambda: self.set_state("menu"))

    def draw_result(self):
        self.header("ROUND RESULT", "HERE IS HOW THIS ROUND PLAYED OUT")
        self.scoreboard()
        r = self.last_round
        self.panel((110, 235, 330, 220), CYAN)
        self.panel((520, 235, 330, 220), PINK)
        self.text("PLAYER", 275, 270, self.small_font, CYAN, True)
        self.text("AI", 685, 270, self.small_font, PINK, True)
        self.text(HANDS[r.player_move], 275, 350, self.hand_font, CYAN, True)
        self.text(HANDS[r.ai_move], 685, 350, self.hand_font, PINK, True)
        self.text(LABELS[r.player_move], 275, 415, self.font, TEXT, True)
        self.text(LABELS[r.ai_move], 685, 415, self.font, TEXT, True)
        message, color = {
            "PLAYER_WON": ("YOU WON THE ROUND!", GREEN),
            "AI_WON": ("THE AI WON THIS ROUND", RED),
            "TIE": ("TIE · PLAY AGAIN", CYAN),
        }[r.result]
        self.text(message, 480, 500, self.title_font, color, True)
        label = "VIEW FINAL SCORE" if self.match.finished else "NEXT ROUND  →"
        self.button(label, (300, 565, 360, 58), self.next_screen, PINK)

    def draw_end(self):
        won = self.match.player_wins >= Match.TARGET_WINS
        self.header("YOU WIN!" if won else "MATCH OVER", "LEARNING HISTORY SUMMARY")
        self.scoreboard()
        freq = dict.fromkeys(MOVES, 0)
        for node in self.ai.history:
            freq[node.value] += 1
        self.panel((145, 235, 670, 200), CYAN)
        self.text("RECORDED MOVES", 480, 270, self.font, TEXT, True)
        for i, move in enumerate(MOVES):
            x = 270 + i * 210
            self.text(HANDS[move], x, 337, self.hand_font, CYAN if i != 1 else PINK, True)
            self.text(f"{LABELS[move]}  {freq[move]}", x, 399, self.small_font, TEXT, True)
        probs = getattr(self.ai.engine, "last_probabilities", None) or dict.fromkeys(MOVES, 1 / 3)
        prediction = "   ·   ".join(f"{LABELS[m]} {probs[m]:.0%}" for m in MOVES)
        self.text("AI'S LAST PREDICTION", 480, 474, self.small_font, MUTED, True)
        self.text(prediction, 480, 505, self.body_font, CYAN, True)
        detector = getattr(self.ai.engine, "last_detector", None)
        if detector:
            self.text(f"STRONGEST PATTERN: {DETECTOR_LABELS.get(detector, detector).upper()}", 480, 538,
                      self.small_font, PINK, True)
        self.button("PLAY AGAIN", (175, 583, 280, 52), self.new_match, PINK)
        self.button("BACK TO MENU", (505, 583, 280, 52), lambda: self.set_state("menu"))

    def draw(self):
        self.buttons = []
        self.background()
        if self.state == "menu":
            self.draw_menu()
        elif self.state == "instructions":
            self.draw_instructions()
        elif self.state == "game":
            self.draw_game()
        elif self.state == "result":
            self.draw_result()
        elif self.state == "end":
            self.draw_end()
        self.text(f"PLAYER // {self.player.name}", 18, 674, self.small_font, MUTED)
        pygame.display.flip()

    def set_state(self, state):
        self.state = state

    def quit(self):
        self.running = False

    def run(self):
        self.draw()
        while self.running:
            transitioned = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                elif not transitioned and event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.set_state("menu")
                        transitioned = True
                    elif self.state == "game" and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                        move = {pygame.K_1: "ROCK", pygame.K_2: "PAPER", pygame.K_3: "SCISSORS"}[event.key]
                        self.play(move)
                        transitioned = True
                    elif self.state == "result" and event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.next_screen()
                        transitioned = True
                elif not transitioned and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for rect, action in self.buttons:
                        if rect.collidepoint(event.pos):
                            action()
                            transitioned = True
                            break
            self.draw()
            self.clock.tick(60)
        pygame.quit()
