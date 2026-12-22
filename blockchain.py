
import hashlib
import json


def calculate_hash(index, timestamp, transactions, previous_hash):
    """
    Generate a unique SHA-256 fingerprint for a block.
    Changing the block contents changes its hash.
    """

    block_data = {
        "index": index,
        "timestamp": timestamp,
        "transactions": transactions,
        "previous_hash": previous_hash
    }

    encoded_data = json.dumps(
        block_data,
        sort_keys=True
    ).encode("utf-8")

    return hashlib.sha256(encoded_data).hexdigest()


def verify_chain(blocks):
    """
    Check every block and its connection to the previous block.

    Returns:
        (True, message) if valid.
        (False, message) if altered.
    """

    if not blocks:
        return False, "Blockchain is empty."

    for position, block in enumerate(blocks):

        # Recalculate the current block's hash.
        expected_hash = calculate_hash(
            block["block_index"],
            block["timestamp"],
            block["transactions"],
            block["previous_hash"]
        )

        # Check whether the block's contents were changed.
        if expected_hash != block["block_hash"]:
            return False, f"Block #{block['block_index']} has been altered!"

        # Check the connection between blocks.
        if position > 0:

            previous_block = blocks[position - 1]

            if block["previous_hash"] != previous_block["block_hash"]:
                return False, f"Block #{block['block_index']} has an invalid connection!"

        else:

            # The first block must be the Genesis Block.
            if block["previous_hash"] != "0":
                return False, "Genesis block is invalid."

    return True, "All blockchain records are valid."


def create_block_hash(block):
    """
    Recalculate a block hash from its stored information.
    """

    return calculate_hash(
        block["block_index"],
        block["timestamp"],
        block["transactions"],
        block["previous_hash"]
    )
