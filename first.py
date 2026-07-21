
# Core rules:
# - Each player flips a card.
# - Higher card wins both.
# - On a tie (“War”), each player puts 3 cards face-down and 1 face-up.
#   The higher battle card wins all cards in the pile.

# Extra Features:
# - 🃏 Joker → Resets opponent's score
# - 👑 King of Spades → Steals 1 point from opponent
# - Save/Load, input validation, progress tracking

# Custom rule
# - Game Cannot End in a Tie

import random, json, os
from collections import deque

# CONSTANTS AND SETTINGS
SAVE_FILE = "pycardwar_save.json"
RANKS = ['2','3','4','5','6','7','8','9','10','J','Q','K','A']
SUITS = ['Hearts','Diamonds','Clubs','Spades']
VALUE_MAP = {r:i for i,r in enumerate(RANKS,start=2)}
JOKER = ("Joker",None)


# INPUT VALIDATION FUNCTIONS
def safe_input(prompt, valid=None):
    # Ask user for string input that matches a list of valid options
    while True:
        ans = input(prompt).strip().lower()
        if not valid or ans in valid:
            return ans
        print(f"❌ Invalid option. Choose from: {', '.join(valid)}")

def safe_int_input(prompt, minv=1, default=50):
    # Ensure numeric input; fallback to default if empty
    while True:
        s = input(prompt).strip()
        if s == "":
            print(f"No input provided — defaulting to {default}.")
            return default
        if s.isdigit() and int(s) >= minv:
            return int(s)
        print(f"❌ Please enter a valid number ≥ {minv}.")

# DECK SETUP
def build_deck(include_jokers=True):
    # Create a 52-card deck (+ optional Joker) and shuffle
    deck = [(r, s) for s in SUITS for r in RANKS]
    if include_jokers:
        deck.append(JOKER)
    random.shuffle(deck)
    return deck

# PLAYER CLASS
class Player:
    # Represents a player in the game (deck, name, score)
    def __init__(self, name, cards=None):
        self.name = name
        self.deck = deque(cards or [])
        self.score = 0

    def draw(self):
        #Draw top card (or None if empty)
        return self.deck.popleft() if self.deck else None

    def receive(self, cards):
        # Add won cards to the bottom of the deck
        self.deck.extend(cards)

    def has_cards(self):
        # Check if player has any cards left
        return bool(self.deck)

    def size(self):
        # Return number of cards remaining
        return len(self.deck)

    def to_dict(self):
        # Convert to dictionary for saving
        return {"name": self.name, "deck": list(self.deck), "score": self.score}

    @staticmethod
    def from_dict(d):
        # Rebuild from dictionary
        p = Player(d['name'], d['deck'])
        p.score = d.get('score', 0)
        return p

# HELPER FUNCTIONS
def card_str(c): r,s=c; return f"{r} of {s}" if s else r
def val(c): r,_=c; return -1 if r=="Joker" else VALUE_MAP.get(r,0)
def is_ah(c): return c==('A','Hearts')
def is_joker(c): return c[0]=="Joker"
def is_ks(c): return c==('K','Spades')

# SAVE / LOAD GAME
def save(state,f=SAVE_FILE):
    # Save current game state to JSON
    try:
        with open(f,"w") as x: json.dump(state,x)
        print("💾 Game saved.")
    except Exception as e: print(f"⚠️ Save failed: {e}")

def load(f=SAVE_FILE):
    # Load previous game if file exists
    if not os.path.exists(f): return None
    try:
        with open(f) as x: return json.load(x)
    except Exception as e:
        print(f"⚠️ Load failed: {e}"); return None

def deal(deck,p1,p2):
    # Distribute shuffled deck evenly between two players
    while deck:
        if deck: p1.deck.append(deck.pop())
        if deck: p2.deck.append(deck.pop())

# WAR LOGIC (3 down + 1 up)
def handle_war(p1, p2, pile):
    # Implements the real 'war' rule: 3 down, 1 up per player
    print("⚔️ War! Each player places 3 cards face down and 1 face up...")
    for _ in range(3):
        if p1.has_cards(): pile.append(p1.draw())
        if p2.has_cards(): pile.append(p2.draw())
    if not p1.has_cards() or not p2.has_cards():
        return p1 if p1.has_cards() else p2  # player with cards left wins

    # Final battle card
    w1, w2 = p1.draw(), p2.draw()
    pile += [w1, w2]
    print(f"{p1.name} plays {card_str(w1)}, {p2.name} plays {card_str(w2)}")

    v1, v2 = val(w1), val(w2)
    if v1 > v2:
        print(f"🏆 {p1.name} wins the war!")
        p1.receive(pile)
        p1.score += 1
        return p1
    elif v2 > v1:
        print(f"🏆 {p2.name} wins the war!")
        p2.receive(pile)
        p2.score += 1
        return p2
    else:
        # Recursive war if tie again
        return handle_war(p1, p2, pile)

# ROUND LOGIC
def play_round(p1,p2,log):
    # Play one round and apply all special card rules
    c1,c2=p1.draw(),p2.draw()
    if not c1 or not c2: return None

    print(f"\n{p1.name} draws {card_str(c1)}")
    print(f"{p2.name} draws {card_str(c2)}")

    # Special Cards
    if is_joker(c1): print(f"🃏 {p1.name}'s Joker resets {p2.name}'s score!"); p2.score=0; log.append((p1.name,"Joker"))
    if is_joker(c2): print(f"🃏 {p2.name}'s Joker resets {p1.name}'s score!"); p1.score=0; log.append((p2.name,"Joker"))
    
    if is_ks(c1) and p2.score>0: p1.score+=1; p2.score-=1; print(f"👑 {p1.name}'s King of Spades steals 1 point from {p2.name}!"); log.append((p1.name,"King of Spades"))
    if is_ks(c2) and p1.score>0: p2.score+=1; p1.score-=1; print(f"👑 {p2.name}'s King of Spades steals 1 point from {p1.name}!"); log.append((p2.name,"King of Spades"))

    # Compare Cards
    v1,v2=val(c1),val(c2)
    if v1>v2:
        print(f"🏆 {p1.name} wins the round!")
        p1.receive([c1,c2]); p1.score+=1
    elif v2>v1:
        print(f"🏆 {p2.name} wins the round!")
        p2.receive([c1,c2]); p2.score+=1
    else:
        # True “war” (3 down + 1 up)
        pile=[c1,c2]
        winner=handle_war(p1,p2,pile)
        if winner: log.append((winner.name,"War Victory"))

# SCORE DISPLAY
def show_scores(p1,p2,cur,total):
    # Show round number, remaining rounds, and both scores
    rem=total-cur
    print(f"\n📊 Round {cur}/{total} | Remaining: {rem}")
    print(f"Scores — {p1.name}: {p1.score} | {p2.name}: {p2.score}")
    print(f"🃏 Decks — {p1.name}: {p1.size()} | {p2.name}: {p2.size()}")

# MAIN GAME LOOP
def main():
    print("=== PythonCardWar ===")

    # Offer to load game if available
    choice="n"
    if os.path.exists(SAVE_FILE):
        choice=safe_input("Load saved game? (y/n): ",["y","n"])

    # Load game or start new
    if choice=="y":
        s=load()
        if s:
            p1,p2=Player.from_dict(s["p1"]),Player.from_dict(s["p2"])
            limit=s["rounds_limit"]; cur=s.get("current_round",0); log=s.get("special_log",[])
        else:
            print("⚠️ Failed to load. Starting new game."); choice="n"

    if choice!="y":
        name1=input("Enter Player 1 name: ").strip() or "Player1"
        name2=input("Enter Player 2 name: ").strip() or "Player2"
        p1,p2=Player(name1),Player(name2)
        deck=build_deck(); deal(deck,p1,p2)
        limit=safe_int_input("Set rounds limit (e.g. 50): ",1,50)
        cur=0; log=[]

    # Main Loop
    while cur<limit and p1.has_cards() and p2.has_cards():
        cur+=1
        print(f"\n--- Round {cur} of {limit} ---")
        play_round(p1,p2,log)
        show_scores(p1,p2,cur,limit)

        cmd=safe_input("Enter [c]ontinue, [s]ave, or [q]uit: ",["c","s","q"])
        if cmd in ["s","q"]:
            save({"p1":p1.to_dict(),"p2":p2.to_dict(),"rounds_limit":limit,"current_round":cur,"special_log":log})
            if cmd=="q": print("👋 Saved and exiting."); return

    # Game Over (Tie Not Allowed – Sudden Death Mode)
    print("\n=== Game Over ===")
    show_scores(p1, p2, cur, limit)

    if p1.score != p2.score:
        # Normal winner
        winner = p1 if p1.score > p2.score else p2
        print(f"🏅 Winner: {winner.name}")
    else:
        # SUDDEN DEATH – NO TIES
        print("\n⚠️ Scores are tied. Entering SUDDEN DEATH mode!")
        print("🎯 Each player draws a single card until someone wins.")

        while True:
            c1 = p1.draw()
            c2 = p2.draw()

            # If a player is out of cards the other player wins
            if not c1:
                print(f"{p1.name} has no cards left! {p2.name} wins by sudden death!")
                winner = p2
                break
            if not c2:
                print(f"{p2.name} has no cards left! {p1.name} wins by sudden death!")
                winner = p1
                break

            print(f"{p1.name} draws {card_str(c1)}")
            print(f"{p2.name} draws {card_str(c2)}")

            # Special cards still apply during sudden death
            if is_joker(c1):
                print(f"🃏 Joker! {p1.name} immediately wins the game!")
                winner = p1
                break
            if is_joker(c2):
                print(f"🃏 Joker! {p2.name} immediately wins the game!")
                winner = p2
                break

            # King of Spades logic
            if is_ks(c1):
                print(f"👑 King of Spades! {p1.name} steals 1 point from {p2.name}!")
            if is_ks(c2):
                print(f"👑 King of Spades! {p2.name} steals 1 point from {p1.name}!")

            # Cards comparison
            v1, v2 = val(c1), val(c2)
            if v1 > v2:
                winner = p1
                print(f"🏆 {p1.name} wins sudden death and the game!")
                break
            elif v2 > v1:
                winner = p2
                print(f"🏆 {p2.name} wins sudden death and the game!")
                break
            else:
                print("⚔️ Sudden death tie — drawing again...")

    print(f"\n🏅 FINAL WINNER: {winner.name}")

    # Cleanup save
    if os.path.exists(SAVE_FILE):
        os.remove(SAVE_FILE)

# PROGRAM ENTRY POINT
if __name__=="__main__":
    main()
