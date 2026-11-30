# AI-generated skeleton for a CMU Graphics card trading game.
from cmu_graphics import *
import random
import math


SUITS = ['Spades', 'Clubs', 'Hearts', 'Diamonds']
SUIT_COLORS = {'Spades': 'black', 'Clubs': 'black',
               'Hearts': 'red', 'Diamonds': 'red'}
STARTING_COINS = 350
ANTE = 50
ROUND_SECONDS = 120


# Stores a player's name, hand and coins.
class Player:
    def __init__(self, name):
        self.name = name
        self.hand = []
        self.coins = STARTING_COINS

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


def goalProbabilities(hand):
    held = dict()
    for suit in SUITS:
        held[suit] = 0
    for card in hand:
        held[card] += 1
    goalWeights = dict()
    for suit in SUITS:
        goalWeights[suit] = 0
    total = 0
    for twelveSuit in SUITS:
        for eightSuit in SUITS:
            if eightSuit == twelveSuit:
                continue
            weight = 1
            for suit in SUITS:
                if suit == twelveSuit:
                    size = 12
                elif suit == eightSuit:
                    size = 8
                else:
                    size = 10
                weight *= math.comb(size, held[suit])
            goalWeights[sameColorSuit(twelveSuit)] += weight
            total += weight
    probs = dict()
    for suit in SUITS:
        probs[suit] = goalWeights[suit] / total if total > 0 else 0.25
    return probs


# Stores the best bid and best ask for each suit as (price, player) or None.
class OrderBook:
    def __init__(self, suits):
        self.bids = dict()
        self.asks = dict()
        for suit in suits:
            self.bids[suit] = None
            self.asks[suit] = None

    # Records a bid if it beats the current one and isn't a self-trade.
    def placeBid(self, player, suit, price):
        ask = self.asks[suit]
        if ask is not None and ask[1] == player and price >= ask[0]:
            return False
        bid = self.bids[suit]
        if bid is None or price > bid[0]:
            self.bids[suit] = (price, player)
            return True
        return False

    # Records an ask if the player owns the card and it beats the current one.
    def placeAsk(self, player, suit, price):
        if suit not in player.hand:
            return False
        bid = self.bids[suit]
        if bid is not None and bid[1] == player and price <= bid[0]:
            return False
        ask = self.asks[suit]
        if ask is None or price < ask[0]:
            self.asks[suit] = (price, player)
            return True
        return False

    # Removes the current bid for a suit.
    def clearBid(self, suit):
        self.bids[suit] = None

    # Removes the current ask for a suit.
    def clearAsk(self, suit):
        self.asks[suit] = None

    # Returns whether the best bid meets the best ask.
    def canTrade(self, suit):
        bid = self.bids[suit]
        ask = self.asks[suit]
        return bid is not None and ask is not None and bid[0] >= ask[0]


# A computer player that guesses the goal suit and trades on it.
class Bot(Player):
    def __init__(self, name, actionDelay=4, confidenceNeeded=0.3, randomness=0.1):
        super().__init__(name)
        self.actionDelay = actionDelay
        self.confidenceNeeded = confidenceNeeded
        self.randomness = randomness
        self.stepsUntilAction = actionDelay
        self.seenCounts = dict()
        for suit in SUITS:
            self.seenCounts[suit] = 0

    # Counts its own hand plus hints from other players' buys.
    def countSeenCards(self, app):
        self.seenCounts = self.countCardsBySuit()
        for buyer, seller, suit, price in app.tradeLog:
            if buyer is not self:
                self.seenCounts[sameColorSuit(suit)] += 0.5

    # Returns the guessed goal suit and a confidence score.
    def guessGoalSuit(self):
        counts = sorted([(self.seenCounts[suit], suit) for suit in SUITS],
                        reverse=True)
        top, twelveSuit = counts[0]
        second = counts[1][0]
        if len(self.hand) == 0:
            confidence = 0
        else:
            confidence = (top - second) / len(self.hand)
        return sameColorSuit(twelveSuit), confidence

    # Counts down, then bids, asks or acts randomly.
    def decideTrade(self, app):
        self.stepsUntilAction -= 1
        if self.stepsUntilAction > 0:
            return
        self.stepsUntilAction = self.actionDelay
        self.countSeenCards(app)
        goalSuit, confidence = self.guessGoalSuit()
        if random.random() < self.randomness:
            suit = random.choice(SUITS)
            if random.random() < 0.5:
                self.tryBuy(app, suit, random.randint(3, 25))
            else:
                self.trySell(app, suit, random.randint(3, 25))
        elif confidence >= self.confidenceNeeded:
            maxPrice = int(10 + 20 * confidence)
            self.tryBuy(app, goalSuit, maxPrice)
            worthless = [suit for suit in SUITS
                         if suit != goalSuit and suit in self.hand]
            if worthless != []:
                self.trySell(app, random.choice(worthless),
                             random.randint(2, 6))

    def tryBuy(self, app, suit, maxPrice):
        ask = app.orderBook.asks[suit]
        if ask is not None and ask[1] is not self and ask[0] <= maxPrice:
            buyCard(app, self, suit, ask[0])
            return
        bid = app.orderBook.bids[suit]
        if bid is not None and bid[1] is self:
            return
        price = 5 if bid is None else bid[0] + 1
        if price <= maxPrice:
            buyCard(app, self, suit, price)

    def trySell(self, app, suit, minPrice):
        if suit not in self.hand:
            return
        bid = app.orderBook.bids[suit]
        if bid is not None and bid[1] is not self and bid[0] >= minPrice:
            sellCard(app, self, suit, bid[0])
            return
        ask = app.orderBook.asks[suit]
        if ask is not None and ask[1] is self:
            return
        sellCard(app, self, suit, minPrice)


class ProbabilityBot(Bot):
    def guessGoalSuit(self):
        probs = goalProbabilities(self.hand)
        bestSuit = SUITS[0]
        for suit in SUITS:
            if probs[suit] > probs[bestSuit]:
                bestSuit = suit
        return bestSuit, probs[bestSuit]

    def decideTrade(self, app):
        self.stepsUntilAction -= 1
        if self.stepsUntilAction > 0:
            return
        self.stepsUntilAction = self.actionDelay
        if random.random() < self.randomness:
            suit = random.choice(SUITS)
            self.trySell(app, suit, random.randint(3, 15))
            return
        goalSuit, probability = self.guessGoalSuit()
        maxPrice = int(probability * 10 + probability * 8)
        if maxPrice >= 1:
            self.tryBuy(app, goalSuit, maxPrice)
        probs = goalProbabilities(self.hand)
        for suit in SUITS:
            if probs[suit] < 0.15 and suit in self.hand:
                self.trySell(app, suit, random.randint(2, 5))
                return


# Sets up app-wide settings that last between games, then starts a game.
def onAppStart(app):
    app.stepsPerSecond = 1
    app.difficulty = 'easy'
    app.showHint = False
    app.hintProbs = dict()
    app.showHelp = False
    startGame(app)


def startGame(app):
    if app.difficulty == 'hard':
        thirdBot = ProbabilityBot('Statistician', 3, 0.0, 0.05)
    else:
        thirdBot = Bot('Counter', 4, 0.1, 0.1)
    app.players = [Player('You'),
                   Bot('Gambler', 2, 0.0, 0.8),
                   thirdBot,
                   Bot('Cautious', 7, 0.2, 0.0)]
    app.roundNumber = 0
    app.showHint = False
    startRound(app)


# Takes the ante, deals a new deck and resets the round state.
def startRound(app):
    app.roundNumber += 1
    for player in app.players:
        player.hand = []
        player.coins -= ANTE
        if isinstance(player, Bot):
            player.stepsUntilAction = player.actionDelay
    deck, app.goalSuit = makeDeck()
    dealCards(deck, app.players)
    app.pot = ANTE * len(app.players)
    app.timeLeft = ROUND_SECONDS
    app.orderBook = OrderBook(SUITS)
    app.tradeLog = []
    app.selectedSuit = None
    app.priceText = ''
    app.message = ''
    app.roundResults = []
    app.gameOver = False
    updateHint(app)


# Creates the shuffled 40-card deck and returns it with the goal suit.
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


# Deals the deck evenly among the players.
def dealCards(deck, players):
    # Deal one card at a time around the table
    for i in range(len(deck)):
        players[i % len(players)].addCard(deck[i])


# Buys at the current ask if the price meets it, otherwise places a bid.
def buyCard(app, player, suit, price):
    if player.coins < price:
        return False
    ask = app.orderBook.asks[suit]
    if ask is not None and suit not in ask[1].hand:
        app.orderBook.clearAsk(suit)
        ask = None
    if ask is not None and price >= ask[0]:
        askPrice, seller = ask
        if seller == player:
            return False
        executeTrade(app, player, seller, suit, askPrice)
        return True
    return app.orderBook.placeBid(player, suit, price)


# Sells at the current bid if the price meets it, otherwise places an ask.
def sellCard(app, player, suit, price):
    if suit not in player.hand:
        return False
    bid = app.orderBook.bids[suit]
    if bid is not None and bid[1].coins < bid[0]:
        app.orderBook.clearBid(suit)
        bid = None
    if bid is not None and price <= bid[0]:
        bidPrice, buyer = bid
        if buyer == player:
            return False
        executeTrade(app, buyer, player, suit, bidPrice)
        return True
    return app.orderBook.placeAsk(player, suit, price)


# Moves one card and the coins, clears the suit's orders and logs the trade.
def executeTrade(app, buyer, seller, suit, price):
    seller.removeCard(suit)
    buyer.addCard(suit)
    buyer.coins -= price
    seller.coins += price
    app.orderBook.clearBid(suit)
    app.orderBook.clearAsk(suit)
    app.tradeLog.append((buyer, seller, suit, price))


# Counts the timer down by one second and ends the round at 0.
def updateRoundTimer(app):
    app.timeLeft -= 1
    if app.timeLeft <= 0:
        app.timeLeft = 0
        endRound(app)


# Pays out, checks for game over and shows the results screen.
def endRound(app):
    payOutRound(app)
    for player in app.players:
        if player.coins < ANTE:
            app.gameOver = True
    total = sum(player.coins for player in app.players) + app.pot
    assert total == STARTING_COINS * len(app.players), total
    setActiveScreen('results')


# Pays $10 per goal-suit card and splits the rest of the pot among the leaders.
def payOutRound(app):
    app.roundResults = []
    goalCounts = dict()
    for player in app.players:
        goalCounts[player] = player.countCardsBySuit()[app.goalSuit]
    for player in app.players:
        payout = 10 * goalCounts[player]
        player.coins += payout
        app.pot -= payout
        app.roundResults.append([player, goalCounts[player], payout])
    mostCards = max(goalCounts.values())
    winners = [row for row in app.roundResults if row[1] == mostCards]
    share = app.pot // len(winners)
    leftover = app.pot % len(winners)
    for row in winners:
        row[0].coins += share
        row[2] += share
    winners[0][0].coins += leftover
    winners[0][2] += leftover
    app.pot = 0
    app.roundResults = [tuple(row) for row in app.roundResults]


def getStartButtonBounds(app):
    buttonWidth = 220
    buttonHeight = 64
    left = (app.width - buttonWidth) / 2
    top = app.height - 120
    return left, top, buttonWidth, buttonHeight


def isStartButton(app, x, y):
    left, top, width, height = getStartButtonBounds(app)
    return (left <= x <= left + width and
            top <= y <= top + height)


def getDifficultyButtonBounds(app, difficulty):
    buttonWidth = 150
    buttonHeight = 52
    gap = 30
    totalWidth = 2 * buttonWidth + gap
    easyLeft = (app.width - totalWidth) / 2
    left = easyLeft if difficulty == 'easy' else easyLeft + buttonWidth + gap
    top = app.height - 220
    return left, top, buttonWidth, buttonHeight


def drawDifficultyButtons(app):
    for difficulty in ('easy', 'hard'):
        left, top, width, height = getDifficultyButtonBounds(
            app, difficulty)
        isSelected = app.difficulty == difficulty
        fillColor = 'gold' if isSelected else 'white'
        borderColor = 'white' if isSelected else 'gray'
        borderWidth = 4 if isSelected else 2
        drawRect(left, top, width, height, fill=fillColor,
                 border=borderColor, borderWidth=borderWidth)
        drawLabel(difficulty.title(), left + width / 2,
                  top + height / 2, size=21, bold=True)


def getDifficultyAt(app, x, y):
    for difficulty in ('easy', 'hard'):
        left, top, width, height = getDifficultyButtonBounds(
            app, difficulty)
        if left <= x <= left + width and top <= y <= top + height:
            return difficulty
    return None


def title_redrawAll(app):
    drawRect(0, 0, app.width, app.height, fill='darkGreen')
    drawLabel('Goal Suit', app.width / 2, 105,
              size=54, bold=True, fill='white')
    drawLabel('Trade cards to collect the hidden goal suit.',
              app.width / 2, 215, size=22, fill='white')
    drawLabel('Each suit has 8, 10, 10, or 12 cards.',
              app.width / 2, 255, size=20, fill='white')
    drawLabel('Bid, ask, and trade before time runs out.',
              app.width / 2, 295, size=20, fill='white')
    drawLabel('Goal-suit cards split the pot at the end of the round.',
              app.width / 2, 335, size=20, fill='white')

    drawDifficultyButtons(app)

    left, top, width, height = getStartButtonBounds(app)
    drawRect(left, top, width, height, fill='gold', border='white',
             borderWidth=3)
    drawLabel('Start', left + width / 2, top + height / 2,
              size=28, bold=True, fill='black')


# Picks a difficulty or starts the game from the title screen.
def title_onMousePress(app, mouseX, mouseY):
    difficulty = getDifficultyAt(app, mouseX, mouseY)
    if difficulty is not None:
        app.difficulty = difficulty
    elif isStartButton(app, mouseX, mouseY):
        startGame(app)
        setActiveScreen('game')


def title_onKeyPress(app, key):
    if key == 'e':
        app.difficulty = 'easy'
    elif key == 'h':
        app.difficulty = 'hard'
    elif key == 'enter':
        startGame(app)
        setActiveScreen('game')


def game_redrawAll(app):
    drawRect(0, 0, app.width, app.height, fill='darkGreen')
    drawLabel(f'Time: {app.timeLeft}', 90, 28,
              size=22, bold=True, fill='white')
    drawLabel(f'Pot: {app.pot}', app.width - 90, 28,
              size=22, bold=True, fill='gold')
    drawLabel(f'Round {app.roundNumber}', app.width / 2, 28,
              size=22, bold=True, fill='white')
    drawOpponents(app)
    drawOrderBook(app)
    drawHand(app)
    drawBuySellButtons(app)
    drawPriceEntry(app)
    drawMessage(app)
    drawHint(app, 5, 440)
    if app.showHelp:
        drawHelpOverlay(app)


# Advances the timer, lets each bot act, then refreshes the hint.
def game_onStep(app):
    if app.showHelp: 
        return
    updateRoundTimer(app)
    if app.timeLeft <= 0:
        return
    for bot in app.players[1:]:
        bot.decideTrade(app)
    updateHint(app)


def updateHint(app):
    if app.showHint:
        app.hintProbs = goalProbabilities(app.players[0].hand)


def setTradeMessage(app, action, suit, price, success, tradesBefore):
    player = app.players[0]
    if not success:
        if action == 'buy':
            own = app.orderBook.asks[suit]
        else:
            own = app.orderBook.bids[suit]
        if own is not None and own[1] == player:
            app.message = 'Order not placed: it would trade with your own order'
        else:
            app.message = 'Order not placed: a better order already exists'
    elif len(app.tradeLog) > tradesBefore:
        tradePrice = app.tradeLog[-1][3]
        verb = 'Bought' if action == 'buy' else 'Sold'
        app.message = f'{verb} {suit} for {tradePrice}'
    else:
        kind = 'Bid' if action == 'buy' else 'Ask'
        app.message = f'{kind} placed: {suit} at {price}'


def tryTrade(app, action, suit, price):
    player = app.players[0]
    if action == 'buy' and player.coins < price:
        app.message = "You can't afford that"
        return
    if action == 'sell' and suit not in player.hand:
        app.message = f"You don't have any {suit}"
        return
    tradesBefore = len(app.tradeLog)
    if action == 'buy':
        success = buyCard(app, player, suit, price)
    else:
        success = sellCard(app, player, suit, price)
    setTradeMessage(app, action, suit, price, success, tradesBefore)
    updateHint(app)


def game_onMousePress(app, mouseX, mouseY):
    suit = getCardAt(app, mouseX, mouseY)
    if suit is not None:
        app.selectedSuit = suit
        app.message = f'Selected {suit}'
        return
    button = getButtonAt(app, mouseX, mouseY)
    if button is None:
        return
    action, suit = button
    if action == 'buy':
        ask = app.orderBook.asks[suit]
        if ask is None:
            app.message = 'No one is selling'
        elif ask[1] == app.players[0]:
            app.message = "That's your own ask"
        else:
            tryTrade(app, 'buy', suit, ask[0])
    else:
        bid = app.orderBook.bids[suit]
        if bid is None:
            app.message = 'No one is buying'
        elif bid[1] == app.players[0]:
            app.message = "That's your own bid"
        else:
            tryTrade(app, 'sell', suit, bid[0])


# Handles price typing, bid/ask keys, hints, help and the end-round shortcut.
def game_onKeyPress(app, key):
    if key.isdigit():
        if len(app.priceText) < 3:
            app.priceText += key
    elif key == 'backspace':
        app.priceText = app.priceText[:-1]
    elif key == 'b' or key == 'a':
        if app.selectedSuit is None:
            app.message = 'Click a card to pick a suit first'
        elif app.priceText == '':
            app.message = 'Type a price first'
        elif int(app.priceText) == 0:
            app.message = 'Price must be at least 1'
            app.priceText = ''
        else:
            price = int(app.priceText)
            app.priceText = ''
            action = 'buy' if key == 'b' else 'sell'
            tryTrade(app, action, app.selectedSuit, price)
    elif key == 'h':
        if app.difficulty == 'hard':
            app.message = 'Hints are off on Hard'
        else:
            app.showHint = not app.showHint
            updateHint(app)
    elif key == '?':
        app.showHelp = not app.showHelp
    elif key == 'e':
        endRound(app)


def getSuitSymbol(suit):
    symbols = {'Spades': '♠', 'Clubs': '♣',
               'Hearts': '♥', 'Diamonds': '♦'}
    return symbols[suit]


def getHandCardBounds(app, index):
    cardWidth = 115
    cardHeight = 145
    gap = 20
    handWidth = len(SUITS) * cardWidth + (len(SUITS) - 1) * gap
    left = (app.width - handWidth) / 2 + index * (cardWidth + gap)
    top = app.height - cardHeight - 45
    return left, top, cardWidth, cardHeight


def drawCard(left, top, width, height, suit, count, isSelected):
    borderColor = 'gold' if isSelected else 'dimGray'
    borderWidth = 5 if isSelected else 2
    symbol = getSuitSymbol(suit)
    color = SUIT_COLORS[suit]

    drawRect(left, top, width, height, fill='white',
             border=borderColor, borderWidth=borderWidth)
    drawLabel(count, left + 17, top + 18,
              size=18, bold=True, fill=color)
    drawLabel(symbol, left + width / 2, top + height / 2,
              size=52, fill=color)
    drawLabel(count, left + width - 17, top + height - 18,
              size=18, bold=True, fill=color)


def drawHand(app):
    player = app.players[0]
    counts = player.countCardsBySuit()

    drawLabel('Your Hand', app.width / 2, app.height - 212,
              size=22, bold=True, fill='white')
    for index in range(len(SUITS)):
        suit = SUITS[index]
        left, top, width, height = getHandCardBounds(app, index)
        drawCard(left, top, width, height, suit, counts[suit],
                 suit == app.selectedSuit)
    drawLabel(f'Coins: {player.coins}', app.width / 2, app.height - 18,
              size=20, bold=True, fill='gold')


def getCardAt(app, x, y):
    for index in range(len(SUITS)):
        left, top, width, height = getHandCardBounds(app, index)
        if left <= x <= left + width and top <= y <= top + height:
            return SUITS[index]
    return None


def getOpponentBounds(app, index, count):
    # Modified by me: height is 88 here instead of being overwritten in drawOpponents
    gap = 15
    leftMargin = 40
    totalWidth = app.width - 2 * leftMargin
    boxWidth = (totalWidth - gap * (count - 1)) / count
    left = leftMargin + index * (boxWidth + gap)
    return left, 60, boxWidth, 88


def drawOpponents(app):
    opponents = app.players[1:]
    speedLabels = {2: 'Fast', 4: 'Normal', 7: 'Cautious'}
    for index in range(len(opponents)):
        opponent = opponents[index]
        left, top, width, height = getOpponentBounds(
            app, index, len(opponents))
        statusColor = ('green' if opponent.stepsUntilAction <= 1
                       else 'lightGray')
        speedLabel = speedLabels.get(opponent.actionDelay, 'Normal')

        drawRect(left, top, width, height, fill='seagreen',
                 border='white', borderWidth=2)
        drawCircle(left + width - 16, top + 16, 7,
                   fill=statusColor, border='white')
        drawLabel(opponent.name, left + width / 2, top + 17,
                  size=18, bold=True, fill='white')
        drawLabel(f'Coins: {opponent.coins}',
                  left + width / 2, top + 39,
                  size=15, fill='gold')
        drawLabel(f'Cards: {len(opponent.hand)}',
                  left + width / 2, top + 59,
                  size=15, fill='white')
        drawLabel(speedLabel, left + width / 2, top + 78,
                  size=14, fill='white')


def getOrderBookBounds(app):
    return 50, 155, 500, 36, 40


def getOrderText(order):
    if order is None:
        return '—'
    price, player = order
    return f'{price} ({player.name})'


def drawOrderBook(app):
    left, top, width, headerHeight, rowHeight = getOrderBookBounds(app)
    tableHeight = headerHeight + len(SUITS) * rowHeight
    suitX = left + 90
    bidX = left + 270
    askX = left + 430

    drawRect(left, top, width, tableHeight, fill='white',
             border='gold', borderWidth=3)
    drawRect(left, top, width, headerHeight, fill='gold')
    drawLabel('Suit', suitX, top + headerHeight / 2,
              size=17, bold=True)
    drawLabel('Best Bid', bidX, top + headerHeight / 2,
              size=17, bold=True)
    drawLabel('Best Ask', askX, top + headerHeight / 2,
              size=17, bold=True)

    for index in range(len(SUITS)):
        suit = SUITS[index]
        rowTop = top + headerHeight + index * rowHeight
        if index % 2 == 1:
            drawRect(left, rowTop, width, rowHeight, fill='gainsboro')
        drawLine(left, rowTop, left + width, rowTop, fill='gray')
        drawLabel(f'{getSuitSymbol(suit)} {suit}', suitX,
                  rowTop + rowHeight / 2, size=17,
                  fill=SUIT_COLORS[suit])
        drawLabel(getOrderText(app.orderBook.bids[suit]), bidX,
                  rowTop + rowHeight / 2, size=15)
        drawLabel(getOrderText(app.orderBook.asks[suit]), askX,
                  rowTop + rowHeight / 2, size=15)


def getTradeButtonBounds(app, index, action):
    buttonWidth = 82
    buttonHeight = 34
    gap = 10
    buyLeft = app.width - 280
    left = buyLeft if action == 'buy' else buyLeft + buttonWidth + gap
    top = 180 + index * 43
    return left, top, buttonWidth, buttonHeight


def drawBuySellButtons(app):
    for index in range(len(SUITS)):
        suit = SUITS[index]
        buyLeft, top, width, height = getTradeButtonBounds(
            app, index, 'buy')
        sellLeft, _, _, _ = getTradeButtonBounds(app, index, 'sell')
        symbolX = buyLeft - 28

        drawLabel(getSuitSymbol(suit), symbolX, top + height / 2,
                  size=25, fill=SUIT_COLORS[suit])
        drawRect(buyLeft, top, width, height, fill='lightGreen',
                 border='white')
        drawLabel('Buy', buyLeft + width / 2, top + height / 2,
                  size=16, bold=True)
        drawRect(sellLeft, top, width, height, fill='lightCoral',
                 border='white')
        drawLabel('Sell', sellLeft + width / 2, top + height / 2,
                  size=16, bold=True)


def getButtonAt(app, x, y):
    for index in range(len(SUITS)):
        suit = SUITS[index]
        for action in ('buy', 'sell'):
            left, top, width, height = getTradeButtonBounds(
                app, index, action)
            if left <= x <= left + width and top <= y <= top + height:
                return action, suit
    return None


def drawPriceEntry(app):
    left = 50
    top = 365
    width = 390
    height = 48
    selectedSuit = app.selectedSuit if app.selectedSuit is not None else 'None'
    price = app.priceText if app.priceText != '' else '_'

    drawRect(left, top, width, height, fill='white',
             border='gold', borderWidth=2)
    drawLabel(f'Selected: {selectedSuit}    Price: {price}',
              left + width / 2, top + 15,
              size=16, bold=True)
    drawLabel('B = bid, A = ask, H = hint (Easy)',
              left + width / 2, top + 35,
              size=14, fill='dimGray')


def drawMessage(app):
    left = 465
    top = 365
    width = app.width - left - 40
    height = 48
    drawRect(left, top, width, height, fill='seagreen',
             border='white', borderWidth=2)
    drawLabel(app.message, left + width / 2, top + height / 2,
              size=16, fill='white')


def drawPriceChart(app, left, top, width, height):
    drawRect(left, top, width, height, fill='white',
             border='gold', borderWidth=2)
    drawLabel('Trade Prices', left + width / 2, top + 15,
              size=16, bold=True)

    legendY = top + 35
    legendSpacing = width / len(SUITS)
    for index in range(len(SUITS)):
        suit = SUITS[index]
        legendX = left + legendSpacing * (index + 0.5)
        drawLabel(getSuitSymbol(suit), legendX - 22, legendY,
                  size=15, fill=SUIT_COLORS[suit])
        drawLabel(suit, legendX + 10, legendY, size=11)

    plotLeft = left + 42
    plotRight = left + width - 15
    plotTop = top + 55
    plotBottom = top + height - 28
    drawLine(plotLeft, plotTop, plotLeft, plotBottom, fill='black')
    drawLine(plotLeft, plotBottom, plotRight, plotBottom, fill='black')
    drawLabel('0', plotLeft - 14, plotBottom, size=10)
    drawLabel('Trades', (plotLeft + plotRight) / 2, top + height - 10,
              size=10)

    if len(app.tradeLog) == 0:
        drawLabel('No trades yet', (plotLeft + plotRight) / 2,
                  (plotTop + plotBottom) / 2, size=16, fill='dimGray')
        return

    maxPrice = max(trade[3] for trade in app.tradeLog)
    maxPrice = max(1, maxPrice)
    drawLabel(maxPrice, plotLeft - 18, plotTop, size=10)

    pointsBySuit = {suit: [] for suit in SUITS}
    tradeCount = len(app.tradeLog)
    for tradeIndex in range(tradeCount):
        buyer, seller, suit, price = app.tradeLog[tradeIndex]
        if tradeCount == 1:
            x = (plotLeft + plotRight) / 2
        else:
            x = (plotLeft +
                 tradeIndex * (plotRight - plotLeft) / (tradeCount - 1))
        y = plotBottom - price * (plotBottom - plotTop) / maxPrice
        pointsBySuit[suit].append((x, y))

    for suit in SUITS:
        points = pointsBySuit[suit]
        for index in range(1, len(points)):
            oldX, oldY = points[index - 1]
            newX, newY = points[index]
            drawLine(oldX, oldY, newX, newY,
                     fill=SUIT_COLORS[suit], lineWidth=2)
        for x, y in points:
            drawLabel(getSuitSymbol(suit), x, y, size=14,
                      bold=True, fill=SUIT_COLORS[suit])


def drawHint(app, left, top):
    if not app.showHint:
        return
    width = 180
    height = 150
    barLeft = left + 32
    barWidth = 100
    drawRect(left, top, width, height, fill='white',
             border='gold', borderWidth=2)
    drawLabel('Goal Suit Hint', left + width / 2, top + 16,
              size=16, bold=True)
    for index in range(len(SUITS)):
        suit = SUITS[index]
        probability = app.hintProbs[suit]
        rowY = top + 43 + index * 25
        drawLabel(getSuitSymbol(suit), left + 16, rowY,
                  size=16, fill=SUIT_COLORS[suit])
        drawRect(barLeft, rowY - 7, barWidth, 14,
                 fill='lightGray', border='gray')
        if probability > 0:
            drawRect(barLeft, rowY - 7, barWidth * probability, 14,
                     fill=SUIT_COLORS[suit])
        drawLabel(f'{rounded(probability * 100)}%', left + 157, rowY,
                  size=12, bold=True)


def drawHelpOverlay(app):
    panelWidth = 650
    panelHeight = 390
    left = (app.width - panelWidth) / 2
    top = (app.height - panelHeight) / 2
    controls = [
        'Click a card to select a suit',
        'Type digits for a price',
        'B to bid',
        'A to ask',
        'Buy/Sell buttons trade at the current price',
        'H for hints (Easy only)',
        '? for help',
        'E to end the round'
    ]

    drawRect(left, top, panelWidth, panelHeight, fill='black',
             opacity=85, border='gold', borderWidth=3)
    drawLabel('Controls', app.width / 2, top + 38,
              size=30, bold=True, fill='gold')
    for index in range(len(controls)):
        drawLabel(controls[index], app.width / 2,
                  top + 85 + index * 36, size=19, fill='white')


def getResultsTableBounds(app):
    # Modified by me: rowHeight 48 -> 40 and top 230 -> 180 to make room for the price chart
    width = 620
    rowHeight = 40
    left = (app.width - width) / 2
    top = 180
    return left, top, width, rowHeight


def results_redrawAll(app):
    drawRect(0, 0, app.width, app.height, fill='darkGreen')

    heading = 'Game over' if app.gameOver else 'Round Results'
    drawLabel(heading, app.width / 2, 65,
              size=42, bold=True, fill='white')

    symbol = getSuitSymbol(app.goalSuit)
    color = SUIT_COLORS[app.goalSuit]
    drawLabel('Goal Suit:', app.width / 2 - 60, 145,
              size=26, bold=True, fill='white')
    drawLabel(f'{symbol} {app.goalSuit}', app.width / 2 + 85, 145,
              size=30, bold=True, fill=color)
    hint = 'Click to return to the title' if app.gameOver else 'Click for the next round'
    drawLabel(hint, app.width / 2, app.height - 40, size=18, fill='white')

    if app.roundResults:
        left, top, width, rowHeight = getResultsTableBounds(app)
        columnCenters = (left + 120, left + 340, left + 520)
        tableHeight = rowHeight * (len(app.roundResults) + 1)

        drawRect(left, top, width, tableHeight, fill='white',
                 border='gold', borderWidth=3)
        drawRect(left, top, width, rowHeight, fill='gold')
        drawLabel('Player', columnCenters[0], top + rowHeight / 2,
                  size=19, bold=True)
        drawLabel('Goal Cards', columnCenters[1], top + rowHeight / 2,
                  size=19, bold=True)
        drawLabel('Payout', columnCenters[2], top + rowHeight / 2,
                  size=19, bold=True)

        for index in range(len(app.roundResults)):
            player, goalCards, payout = app.roundResults[index]
            rowTop = top + rowHeight * (index + 1)
            if index % 2 == 1:
                drawRect(left, rowTop, width, rowHeight, fill='gainsboro')
            drawLine(left, rowTop, left + width, rowTop, fill='gray')
            drawLabel(player.name, columnCenters[0], rowTop + rowHeight / 2,
                      size=18)
            drawLabel(goalCards, columnCenters[1], rowTop + rowHeight / 2,
                      size=18)
            drawLabel(payout, columnCenters[2], rowTop + rowHeight / 2,
                      size=18)
    else:
        drawLabel('No round results yet.', app.width / 2, 280,
                  size=22, fill='white')
    chartWidth = 620
    drawPriceChart(app, (app.width - chartWidth) / 2, 392,
                   chartWidth, 200)


# Returns to the title on game over, otherwise starts the next round.
def results_onMousePress(app, mouseX, mouseY):
    if app.gameOver:
        setActiveScreen('title')
    else:
        startRound(app)
        setActiveScreen('game')


# Starts the app on the title screen.
def main():
    runAppWithScreens(initialScreen='title', width=900, height=650)


main()