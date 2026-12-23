"""
Author: Tony Pescatore
Major:  Computer Science
Creation Date: December 14, 2026
Filename: message_protocol.py
Purpose: Houses the message protocol for communication between clients and the server.
"""

# Imports
import json
import struct

# Generous max message size - 1MB
MAX_MESSAGE_SIZE = 1024 * 1024


# Protocol Error type
# For debugging and more helpful error catching
# Raised when an invalid network message is received.
class ProtocolError(Exception):
    pass


# Receive Exact Bytes
# Receives the requested number of bytes from a socket.
# Params:   sock - socket connection
#           size - number of bytes to receive
# Returns: bytes - received data, or None if the connection closes cleanly
def receive_exact_bytes(sock, size):
    data = bytearray()

    while len(data) < size:
        chunk = sock.recv(size - len(data))

        if not chunk:
            if not data:
                return None

            raise ProtocolError("Connection closed during message reception!")

        data.extend(chunk)

    return bytes(data)


# Send Message
# Serializes and sends a JSON message with its length prefix.
# Params:   sock - socket connection
#           message - dictionary containing message data
# Returns: None
def send_message(sock, message):

    if not isinstance(message, dict):
        raise ProtocolError("Messages must be dictionaries!")

    try:
        message_bytes = json.dumps(message).encode("utf-8")

    except (TypeError, ValueError) as error:
        raise ProtocolError("Message could not be serialized!") from error

    message_length = len(message_bytes)

    if message_length > MAX_MESSAGE_SIZE:
        raise ProtocolError("Message exceeds maximum allowed size!")

    # Encode message length as an unsigned 4-byte integer
    header = struct.pack("!I", message_length)

    # Send header and message together
    sock.sendall(header + message_bytes)


# Receive Message
# Receives and deserializes a length-prefixed JSON message.
# Params: sock - socket connection
# Returns: dict - received message, or None if the connection closes cleanly
def receive_message(sock):
    # Receive message length - 4 bytes
    header = receive_exact_bytes(sock, 4)

    if header is None:
        return None

    # Get message length
    message_length = struct.unpack("!I", header)[0]

    if message_length == 0 or message_length > MAX_MESSAGE_SIZE:
        raise ProtocolError("Invalid message length!")

    # Receive the complete message
    message_bytes = receive_exact_bytes(sock, message_length)

    if message_bytes is None:
        raise ProtocolError("Connection closed before message was received!")

    # Deserialize JSON
    try:
        message = json.loads(message_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProtocolError("Received malformed JSON message!") from error

    if not isinstance(message, dict):
        raise ProtocolError("Received message must be a dictionary!")

    return message
