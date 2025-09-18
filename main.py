#Simple blockchain from scratch
# The system following very simple set of rules which make sense for
# a basic token system :
# - The sum of deposits and withdrawals must be 0
        # (tokens are neither created nor destroyed)
# - A user's account must have sufficient funds to cover any withdrawals

import  hashlib, json, sys
import random # for makeTransaction method
import copy #for coping the chain


def hashMe(msg = "") -> str:
    # For convenience, this is a helper function that wrap hashing algorithm
    if type(msg) != str:
        msg = json.dumps(msg, sort_keys= True) # If you don't soft keys, you can't guarantee repeatability

    if sys.version_info.major == 2: # Use for Python 2
        #return unicode(hashlib.sha256(msg).hexdigest(), 'utf-8')
        return ""
    else:
        return hashlib.sha256(str(msg).encode('utf-8')).hexdigest()


random.seed(0)

def makeTransaction(maxValue: int = 3) -> dict:
    # Creating random transaction in range (1, maxValue)

    sign = int(random.getrandbits(1)) * 2 - 1 # Randomly choosing 1 or -1 as
            # a sign for the next calculations

    amount = random.randint(1, maxValue)
    alicePays = sign * amount
    bobPays = -1 * alicePays

    # Always will return a transaction that respect the conservation of tokens
    # !!! Don't do anything to check whether these overdraft an accounts
    return {u"Alice":alicePays, u"Bob":bobPays}


def updateState(txn: dict, state: dict) -> dict:
    # Inputs: tnx, state: dicts keyed with account names,
    # holding numeric values for transfer amount (txn) (transactions data)
    # or current account balance (state)
    # Returns: State dict with updated balance and with additionally added
    # account names if necessary
    # NOTE: Does not validate the transactions
    # (check if the transaction is possible according to current
    # account balance) - just update the state!!!
    state = state.copy() # creating a copy of state dict to avoid any confusion
                        # as a dictionary are mutable type
    for key in txn:
        if key in state.keys():
            state[key] += txn[key]
        else:
            state[key] = txn[key]
    return state


def isValidTxn(txn: dict, state: dict) -> bool:
    # Assume that the transaction in txn:dict is keyed with
    # account name properly

    #If the sum of the deposits and withdraws in txn:dict aren't equal to 0,
    # instantly return False
    if sum(txn.values()) != 0:
        return False

    #Check if the transactions doesn't cause an overdraft
    # at any of the balances
    for key in txn.keys():
        if key in state.keys():
            acctBalance = state[key]
        else:
            acctBalance = 0 # Account name don't exist in the state dict
        if (acctBalance + txn[key]) < 0: #Transaction overdrafting current Account balance
            return False

    return True


def makeBlock(txns, chain: list):
    parentBlock = chain[-1] #current last block in the chain is a "parent"
                            # for the new one
    parentHash = parentBlock[u"hash"]
    blockNumber = parentBlock[u"contents"][u"blockNumber"] + 1
    txnCount = len(txns)
    blockContents = {u"blockNumber": blockNumber, u"parentHash": parentHash,
                     u"txnCount": txnCount, "txns": txns}
    blockHash = hashMe(blockContents)
    block = {u"hash": blockHash, u"contents": blockContents}

    return block


def checkBlockHash(block):
    # Raise an exception if the hash does not match the block contents
    expectedHash = hashMe(block["contents"])
    if block["hash"] != expectedHash:
        raise  Exception("Hash doesn't match contents of block %s"
                         %block["contents"]["blockNumber"])
    return


def checkBlockValidity(block, parent, state):
    # Should check following contributions:
    # - Each of the transactions are valid updates to the system state
    # - Block hash is valid for the block contents
    # - Block number increments the parent block number by 1
    # - Accurately references the parent block's hash
    parentNumber = parent["contents"]["blockNumber"]
    parentHash = parent["hash"]
    blockNumber = block["contents"]["blockNumber"]

    # Check the transaction validity;
    # throw an error if an invalid transaction was found
    for txn in block["contents"]["txns"]:
        if isValidTxn(txn, state):
            state = updateState(txn, state)
        else:
            raise Exception("Invalid transaction in block %s: %s"
                            %(blockNumber,txn))

    checkBlockHash(block) # Check hash integrity; raises error if inaccurate

    # Check validity of block number
    if blockNumber != (parentNumber + 1) :
        raise Exception("Hash does not match contents of block %s"%blockNumber)
    # Check validity of block reference to the parent block's hash
    if block["contents"]["parentHash"] != parentHash:
        raise Exception("Parent hash not accurate at block %s"%blockNumber)

    return state


def checkChain(chain):
    # Work through the chain from the genesis block (which gets special treatment)
    # checking that all transactions are internally valid,
    # that the transactions do not cause an overdraft,
    # and that the blocks are linked by their hashes.
    # This returns the state as a dictionary of accounts and balances,
    # or returns False if an error was detected

    # Data input processing: Make sure that the chain is a list of dits
    if type(chain) == str:
        try:
            chain = json.loads(chain)
            assert(type(chain) == list)
        except: # This is a crude catch-all
            return False
    elif type(chain) != list:
        return False

    state = {}

    # Checking the genesis block
    # should check following conditions:
    # - Each of the transactions are valid updates to the system state
    # - Block hash is valid for the block contents
    for txn in chain[0]["contents"]["txns"]:
        state = updateState(txn, state)
    checkBlockHash(chain[0])
    parent = chain[0]

    # Checking subsequent blocks after genesis block:
    # These additionally need to check
    # - the reference to the parent block's hash
    # - the validity of the block number
    for block in chain[1:]:
        state = checkBlockValidity(block, parent, state)
        parent = block

    return state


#Creating genesis block and running Chain with it
state = {u"Alice": 50, u"Bob": 50} # Define the initial state
genesisBlockTxns = [state]
genesisBlockContents = {u"blockNumber": 0,
                        u"parentHash": None,
                        u"txnCount": 1,
                        u"txns": genesisBlockTxns} #Block txns (initial state for genesis block)
                                                                    # and meta info
genesisHash = hashMe(genesisBlockContents)
genesisBlock = {u"hash": genesisHash, u"contents": genesisBlockContents}
genesisBlockStr = json.dumps(genesisBlock, sort_keys=True)

chain = [genesisBlock] # Chain running!!!


txnBuffer = [makeTransaction() for i in range(30)] #Creating list with transactions

blockSizeLimit = 5 #Arbitrary number of transactions pre block -
                    # this is chosen by the block miner, and can vary between blocks!

while len(txnBuffer) > 0:
    bufferStartSize = len(txnBuffer)

    #Gather a set of valid transactions for inclusion
    txnList = []
    while (len(txnBuffer)) > 0 and (len(txnList) < blockSizeLimit):
        newTxn = txnBuffer.pop()
        validTxn = isValidTxn(newTxn, state) # Will return False if txn is invalid

        if validTxn:
            txnList.append(newTxn)
            state = updateState(newTxn, state)
        else:
            print("ignored transaction")
            sys.stdout.flush()
            continue

    #Make a block with txnList content after it reached limit size (blocksSizeLimit) or
    # txnBuffer is empty (means all transactions from the list were processed)
    myBlock = makeBlock(txnList, chain)
    chain.append(myBlock)

#Test prints
print(chain[0])
print(chain[1])
print(state)
print(checkChain(chain))

#Chain can be loaded as a text file, e.g. from backup or smth,
# we can check the integrity of the chain and create the current state
chainAsText = json.dumps(chain, sort_keys=True)
print(checkChain(chainAsText))


            # The final Blockchain Architecture
# Simulating new node's work with blockchain
nodeBchain = copy.copy(chain) #node "downloading" a copy of the blockchain
nodeBtxns = [makeTransaction() for i in range(5)]
newBlock = makeBlock(nodeBtxns, nodeBchain)

print("Blockchain on Node A is currently %s blocks long"%len(chain))

# Validation of the block created by the node before adding it to the actual chain
try:
    print("New Block Received; checking validity...")
    state = checkBlockValidity(newBlock, chain[-1], state)
    #Update the state, will throw an error if the block is invalid!!!
    chain.append(newBlock)
except:
    print("Invalid block; ignoring and waiting for the next block...")

print("Blockchain on Node A is now %s blocks long"%len(chain))




    # isValidTxn() method test
# state = {u'Alice':5,u'Bob':5}
#
# print(isValidTxn({u'Alice': -3, u'Bob': 3},state))  # Basic transaction- this works great!
# print(isValidTxn({u'Alice': -4, u'Bob': 3},state))  # But we can't create or destroy tokens!
# print(isValidTxn({u'Alice': -6, u'Bob': 6},state))  # We also can't overdraft our account.
# print(isValidTxn({u'Alice': -4, u'Bob': 2,'Lisa':2},state)) # Creating new users is valid
# print(isValidTxn({u'Alice': -4, u'Bob': 3,'Lisa':2},state)) # But the same rules still apply!


