# AI-generated skeleton for a CMU Graphics card trading game.
import random
from cmu_graphics import *

SUITS = ['Spades', 'Clubs', 'Hearts', 'Diamonds']
SUIT_COLORS = {'Spades': 'black', 'Clubs': 'black',
               'Hearts': 'red', 'Diamonds': 'red'}
STARTING_COINS = 350
ANTE = 50
ROUND_SECONDS = 120

# TODO: Store a player's name, hand, coins, and trading state.
class Player:
    def __init__(self, name):
        self.name = name
        self.hand = []
        self.coins = STARTING_COINS - ANTE

    def addCard(self, card):
        self.hand.append(card)

    def removeCard(self, card):
        self.hand.remove(card)

    def countCardsBySuit(self):
        counts = dict()
        for suit in SUITS:
            counts[suit] = 0
        for card in self.hand:
            counts[card] += 1
        return counts

def sameColorSuit(suit):
    # The other suit of the same color (Spades <-> Clubs, Hearts <-> Diamonds)
    for other in SUITS:
        if other != suit and SUIT_COLORS[other] == SUIT_COLORS[suit]:
            return other



# TODO: Store one current bid and one current ask for each suit.
class OrderBook:
    def __init__(self, suits):
        self.bids = dict()
        self.asks = dict()
        for suit in suits:
            self.bids[suit] = None
            self.asks[suit] = None

    # TODO: Record one player's bid for a suit.
    def placeBid(self, player, suit, price):
        ask = self.asks[suit]
        if ask != None and ask[1] == player and price >= ask[0]:
            return False
        bid = self.bids[suit]
        if bid == None or price > bid[0]:
            self.bids[suit] = (price, player)
            return True
        return False

    # TODO: Record one player's ask for a suit.
    def placeAsk(self, player, suit, price):
        if suit not in player.hand:
            return False
        bid = self.bids[suit]
        if bid != None and bid[1] == player and price <= bid[0]:
            return False
        ask = self.asks[suit]
        if ask == None or price < ask[0]:
            self.asks[suit] = (price, player)
            return True
        return False

    # TODO: Remove the current bid for a suit.
    def clearBid(self, suit):
        self.bids[suit] = None

    # TODO: Remove the current ask for a suit.
    def clearAsk(self, suit):
        self.asks[suit] = None

    # TODO: Return whether a bid and ask can produce a trade.
    def canTrade(self, suit):
        bid = self.bids[suit]
        ask = self.asks[suit]
        return bid != None and ask != None and bid[0] >= ask[0]


# TODO: Represent a computer player that evaluates cards and possible trades.
class Bot(Player):
    def __init__(self, name):
        super().__init__(name)

    # TODO: Update the bot's count of seen cards by suit.
    def countSeenCards(self, visibleCards):
        pass

    # TODO: Guess the goal suit from the bot's available information.
    def guessGoalSuit(self):
        pass

    # TODO: Choose whether to bid, ask, trade, or wait.
    def decideTrade(self, orderBook):
        pass


# TODO: Initialize the app's shared MVC model and starting screen.
def onAppStart(app):
    pass


# TODO: Reset all model values needed for a new round.
def startRound(app):
    app.players = [Player('You'), Bot('Bot A'), Bot('Bot B'), Bot('Bot C')]
    deck, app.goalSuit = makeDeck()
    dealCards(deck, app.players)
    app.pot = ANTE * len(app.players)
    app.timeLeft = ROUND_SECONDS
    app.orderBook = OrderBook(SUITS)
    app.tradeLog = []


# TODO: Create and return the complete shuffled deck.
def makeDeck():
    # One suit has 12 cards, one has 8, the other two have 10.
    # The goal suit is the other suit of the same color as the 12-card suit.
    twelveSuit = random.choice(SUITS)
    remaining = [suit for suit in SUITS if suit != twelveSuit]
    eightSuit = random.choice(remaining)
    deck = []
    for suit in SUITS:
        if suit == twelveSuit:
            deck += [suit] * 12
        elif suit == eightSuit:
            deck += [suit] * 8
        else:
            deck += [suit] * 10
    random.shuffle(deck)
    return deck, sameColorSuit(twelveSuit)


# TODO: Deal the deck among the human player and bots.
def dealCards(deck, players):
    # Deal one card at a time around the table
    for i in range(len(deck)):
        players[i % len(players)].addCard(deck[i])


# TODO: Submit a bid to buy one card of the selected suit.
def buyCard(app, player, suit, price):
    if player.coins < price:
        return False
    ask = app.orderBook.asks[suit]
    if ask != None and suit not in ask[1].hand:
        app.orderBook.clearAsk(suit)
        ask = None
    if ask != None and price >= ask[0]:
        askPrice, seller = ask
        if seller == player:
            return False
        executeTrade(app, player, seller, suit, askPrice)
        return True
    return app.orderBook.placeBid(player, suit, price)



# TODO: Submit an ask to sell one card of the selected suit.
def sellCard(app, player, suit, price):
    if suit not in player.hand:
        return False
    bid = app.orderBook.bids[suit]
    if bid != None and bid[1].coins < bid[0]:
        app.orderBook.clearBid(suit)
        bid = None
    if bid != None and price <= bid[0]:
        bidPrice, buyer = bid
        if buyer == player:
            return False
        executeTrade(app, buyer, player, suit, bidPrice)
        return True
    return app.orderBook.placeAsk(player, suit, price)

# TODO: Transfer a card and coins between matched players.
def executeTrade(app, buyer, seller, suit, price):
    seller.removeCard(suit)
    buyer.addCard(suit)
    buyer.coins -= price
    seller.coins += price
    app.orderBook.clearBid(suit)
    app.orderBook.clearAsk(suit)
    app.tradeLog.append((buyer, seller, suit, price))


# TODO: Update the countdown using the elapsed timer interval.
def updateRoundTimer(app):
    pass


# TODO: End the round when the timer reaches zero.
def endRound(app):
    pass


# TODO: Calculate and award the goal-suit payout to players.
def payOutRound(app):
    pass


# TODO: Draw the title screen and its start control.
def title_redrawAll(app):
    pass


# TODO: Handle clicks on the title screen.
def title_onMousePress(app, mouseX, mouseY):
    pass


# TODO: Draw the game table, market, timer, and player information.
def game_redrawAll(app):
    pass


# TODO: Advance the timer and let bots consider trades.
def game_onStep(app):
    pass


# TODO: Handle game-screen selections and button clicks.
def game_onMousePress(app, mouseX, mouseY):
    pass


# TODO: Handle keyboard input for prices or game controls.
def game_onKeyPress(app, key):
    pass


# TODO: Draw the human player's cards.
def drawHand(app, player):
    pass


# TODO: Draw the buy buttons for every suit.
def drawBuyButtons(app):
    pass


# TODO: Draw the sell buttons for every suit.
def drawSellButtons(app):
    pass


# TODO: Draw the current bid and ask for each suit.
def drawOrderBook(app):
    pass


# TODO: Draw final scores, payouts, and replay controls.
def results_redrawAll(app):
    pass


# TODO: Handle replay or return-to-title clicks.
def results_onMousePress(app, mouseX, mouseY):
    pass

# TODO: Start the CMU Graphics app with the title screen active.
def main():
    pass
