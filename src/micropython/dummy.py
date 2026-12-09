# All microbits in a group should be on the same radio channel
radioChannel = 1 # If compiled through the web interface, this will be replaced with the value from the settings page.

# Imports go at the top
from microbit import *
import machine
import struct
import radio
import random
import music
import time

uart.init()
print("#dummy&") # Indicate that this is a dummy micro:bit, so that the computer doesn't try to send messages to it

id_number = "0"
device_name = ""
message_number = 0
recipient_index = 0
known_recipients = 0
known_recipient_list = []
encryptable = False
auto_encryptable = False
allow_recipient = False
output_message = []
wrong_message = False
pitch_list = [6, 8, 10, 12]
last_recorded_message = 0
reset_microbit_time = False
last_ping_received = 0
PING_INACTIVITY_TIMEOUT = (
    15000  # Should reset the microbit after 15 seconds of no pings
)


def show_inner_dot_animation():
    frames = [
        "00000:09000:00000:00000:00000",
        "00000:00900:00000:00000:00000",
        "00000:00090:00000:00000:00000",
        "00000:00000:00090:00000:00000",
        "00000:00000:00000:00090:00000",
        "00000:00000:00000:00900:00000",
        "00000:00000:00000:09000:00000",
        "00000:00000:09000:00000:00000",
    ]

    frame = time.ticks_ms() // 120 % len(frames)
    display.show(Image(frames[frame]))


led_images = []
fallback_happy_image = [
    [0, 0, 0, 0, 0],
    [0, 1, 0, 1, 0],
    [0, 0, 0, 0, 0],
    [1, 0, 0, 0, 1],
    [0, 1, 1, 1, 0],
]

send_image_base = [
    [0, 0, 1, 0, 0],
    [0, 1, 1, 1, 0],
    [1, 0, 1, 0, 1],
    [0, 0, 1, 0, 0],
    [0, 0, 1, 0, 0],
]

send_image_offsets = [3, 2, 1, 0, -1, -2, -3, -4, -5]

###################################################
## Received message structure
###################################################
message_construct_index = [False, False, False, False, False]
message_construct = ["", "", "", "", ""]
message_complete = False
message_sender = 0
message_recipient = ""
code_string = ""
packed_received_image = ""

###################################################
## micro:bit states:
###################################################
known = False
last_known_ping = 0
choosing_content = False
choosing_recipient = False
encrypting_message = False
sending_message = False
ready_to_send = False
code = []
should_beep = False

###################################################
## Setup for the radio:
###################################################
radio.config(group=radioChannel, data_rate=radio.RATE_1MBIT, queue=10, channel=42)
radio.on()


###################################################
## Setup for actual ID
###################################################
def microbit_friendly_name():
    """Generates a friendly name for the micro:bit based on its unique ID."""
    length = 5
    letters = 5
    codebook = [
        ["z", "v", "g", "p", "t"],
        ["u", "o", "i", "e", "a"],
        ["z", "v", "g", "p", "t"],
        ["u", "o", "i", "e", "a"],
        ["z", "v", "g", "p", "t"],
    ]
    name = []

    # Derive our name from the nrf51822's unique ID
    _, n = struct.unpack("II", machine.unique_id())
    ld = 1
    d = letters

    for i in range(0, length):
        h = (n % d) // ld
        n -= h
        d *= letters
        ld *= letters
        name.insert(0, codebook[i][h])

    return "".join(name)


device_name = str(microbit_friendly_name())

###################################################
## Assisting functions
###################################################


# Function to produce the correct message format with id
def send_message(message_to_send):
    """Sends a message over the radio with the micro:bit's ID prepended."""
    radio.send(device_name + "_" + str(message_to_send))


def get_image(image_index):
    """Returns the image in the specified index, as a string where each row is seperated by a :"""
    return matrix_to_image(get_image_matrix(image_index))


def get_image_matrix(image_index):
    """Returns a received image, or the happy fallback if none are available."""
    if not led_images:
        return fallback_happy_image
    return led_images[image_index % len(led_images)]


def build_send_image(frame_index):
    """Builds a sending animation frame by shifting a base arrow image."""
    image = [[0, 0, 0, 0, 0] for _ in range(5)]
    offset = send_image_offsets[frame_index]
    for y in range(5):
        shifted_y = y + offset
        if shifted_y < 0 or shifted_y > 4:
            continue
        for x in range(5):
            image[shifted_y][x] = send_image_base[y][x]
    return image


def matrix_to_image(matrix):
    """Converts a 5x5 matrix into a string format suitable for display."""
    rows = ["".join(str(int(x) * 9) for x in row) for row in matrix]
    return ":".join(rows)


def set_recipients():
    """Generates a list of known recipient IDs, excluding the micro:bit's own ID."""
    global known_recipient_list

    known_recipient_list = []
    for i in range(known_recipients):
        if i is not int(id_number):
            known_recipient_list.append(i)
    return known_recipient_list


def send_animation():
    """Displays a sending animation on the micro:bit's LED matrix."""
    for i in range(len(send_image_offsets)):
        display.show(Image(matrix_to_image(build_send_image(i))))
        sleep(100)
    display.clear()


def create_encryption(message_list):
    """Applies the encryption code to the message list, flipping bits as specified."""
    for j in range(5):  # Kolonne
        if int(code[j]) > 0:  # hvis koden siger jeg skal flippe
            for k in range(5):  # række
                if message_list[k][j] > 0:
                    message_list[k][j] = 0
                else:
                    message_list[k][j] = 1
    return message_list


def set_column(column_index, value):
    """Sets a specific column on the micro:bit's LED matrix."""
    for row in range(5):
        display.set_pixel(column_index, row, value)


def encrypt_image(image_list):
    """Displays the encrypted image on the micro:bit's LED matrix."""
    sleep(500)
    for j in range(5):  # Kolonne
        set_column(j, 9)  # Light up entire column
        sleep(400)
        set_column(j, 0)  # Clear entire column
        for k in range(5):  # række
            led_strength = int(image_list[k][j])
            display.set_pixel(j, k, led_strength * 9)
        sleep(100)


def random_encrypt_animation():
    display.clear()
    for _ in range(2):
        for j in range(5):
            for k in range(5):
                if random.randint(0, 1) > 0:
                    display.set_pixel(k, j, 9)
                else:
                    display.set_pixel(k, j, 0)
        sleep(500)
    display.clear()


def display_code_input(code):
    """Displays the current code input on the micro:bit's LED matrix."""
    display.clear()
    for i in range(len(code)):
        if int(code[i]) > 0:
            for j in range(5):
                display.set_pixel(i, j, 9)
        else:
            display.set_pixel(i, 2, 9)


def pack_image(matrix):
    """Converts a 5x5 matrix into a 5-char alphanumeric string (A-Z, 0-5)."""
    return "".join(
        chr(v + 65) if v <= 25 else str(v - 26)
        for v in (int("".join(map(str, row)), 2) for row in matrix)
    )


def unpack_image(payload):
    """Converts a 5-char alphanumeric string back into a 5x5 matrix."""
    return [
        [
            int(bit)
            for bit in "{:05b}".format(int(c) + 26 if c.isdigit() else ord(c) - 65)
        ]
        for c in payload
    ]


def check_radio():
    global output_message, code_string, ready_to_send, encrypting_message, choosing_content

    radio_message = radio.receive()
    if radio_message:
        if device_name in radio_message:
            display.clear()
            display.show(int(id_number) + 1)
            output_message = []
            code_string = ""

            # Reset states
            ready_to_send = False
            encrypting_message = False
            choosing_content = False

        if (
            "settings" in radio_message
            or "known" in radio_message
            or "image" in radio_message
            or "removeImg" in radio_message
            or "reintroduce" in radio_message
        ):
            machine.reset()

        if "ping" in radio_message:
            global last_ping_received
            last_ping_received = time.ticks_ms()


def both_buttons_pressed():
    """Checks if both buttons A and B are pressed simultaneously."""
    return button_a.is_pressed() and button_b.is_pressed()


last_state_a = False
last_state_b = False


def button_a_was_released():
    global last_state_a

    current_state = button_a.is_pressed()
    # Released means it WAS pressed (True) but is NOW not pressed (False)
    released = (last_state_a == True) and (current_state == False)

    last_state_a = current_state
    return released


def button_b_was_released():
    global last_state_b

    current_state = button_b.is_pressed()
    # Released means it WAS pressed (True) but is NOW not pressed (False)
    released = (last_state_b == True) and (current_state == False)

    last_state_b = current_state
    return released


def reset_button_states():
    global last_state_a, last_state_b
    last_state_a = button_a.is_pressed()
    last_state_b = button_b.is_pressed()

    button_a.was_pressed()  # Reset the was_pressed state
    button_b.was_pressed()  # Reset the was_pressed state


def input_code():
    reset_button_states()
    current_input = []
    flash_char = None
    flash_until = 0

    while len(current_input) < 5:
        check_radio()
        now = time.ticks_ms()

        if button_a_was_released():
            current_input.append("0")
            flash_char = "A"
            flash_until = time.ticks_add(now, 500)
            display.show(flash_char)
            continue

        if button_b_was_released():
            current_input.append("1")
            flash_char = "B"
            flash_until = time.ticks_add(now, 500)
            display.show(flash_char)
            continue

        if flash_char:
            if time.ticks_diff(flash_until, now) > 0:
                display.show(flash_char)
            else:
                flash_char = None
                display_code_input(current_input)

    return current_input


###################################################
## Loop
###################################################
# Code in a 'while True:' loop repeats forever
while True:
    if uart.any():
        print("#dummy&") # Indicate that this is a dummy micro:bit, so that the computer doesn't try to send messages to it
		
	
    # Listen for radio input
    message = radio.receive()
    if message:
        if device_name in message:
            last_ping_received = time.ticks_ms()
            known = True
            if "number" in message:
                id_number = message.split("_")[2]
                known_recipients = int(message.split("_")[3])
                display.show(int(id_number) + 1)
            if "receive" in message:
                messageComponents = message.split("_")

                packed_received_image = str(messageComponents[2])
                message_sender = int(messageComponents[3])
                code_string = messageComponents[4] if encryptable else ""

                message_complete = True
        if "reintroduce" in message:
            known = False
            led_images = []
            message_number = 0
            last_known_ping = time.ticks_ms() - (
                (10 - int(id_number)) * 100
            )  # Offset the time so that the micro:bits don't all respond at once, and so that the micro:bits with the lowest id respond first
            id_number = "0"
            display.clear()
        if "known" in message:
            known_recipients = int(message.split("_")[1])
        if "image" in message:
            # Should check if the image is already in the list before adding it
            packedNewImage = message.split("_")[2]
            unpackedNewImage = unpack_image(packedNewImage)
            if not unpackedNewImage in led_images:
                led_images.append(unpackedNewImage)
                message_number = 0
        if "removeImg" in message:
            packedImageToRemove = message.split("_")[1]
            unpackedImageToRemove = unpack_image(packedImageToRemove)
            if unpackedImageToRemove in led_images:
                led_images.remove(unpackedImageToRemove)
                message_number = message_number % len(led_images) if led_images else 0
        if "settings" in message:
            encryptable = message.split("_")[1] == "1"
            auto_encryptable = message.split("_")[2] == "1"
            allow_recipient = message.split("_")[3] == "1"
            should_beep = message.split("_")[4] == "1"

        if "complete" in message:
            output_message = [[], [], [], [], []]
        if "receive" in message and not allow_recipient:
            messageComponents = message.split("_")

            packed_received_image = str(messageComponents[2])
            message_sender = int(messageComponents[3])

            if encryptable:
                code_string = messageComponents[4]

            if message_sender != int(id_number):
                message_complete = True
        if "ping" in message:
            last_ping_received = time.ticks_ms()

    if known and (time.ticks_ms() - last_ping_received) > PING_INACTIVITY_TIMEOUT:
        machine.reset()  # Reset the micro:bit if no ping has been received for a certain duration

    # When a full message has been received
    if message_complete:
        reset_button_states()  # Reset button states to avoid accidental presses

        if should_beep:
            for i, pitch in enumerate(pitch_list):
                if wrong_message:
                    music.pitch(pitch_list[(len(pitch_list) - 1) - i] * 100)
                else:
                    music.pitch(pitch * 100)
                sleep(150)
            music.stop()

        output_message = unpack_image(packed_received_image)
        code = list(code_string)

        display.show(Image(matrix_to_image(output_message)))

        sleep(
            int(id_number) * 50
        )  # Offset the time so that the micro:bits don't all respond at once, and so that the micro:bits with the lowest id respond first
        send_message("complete")

        if encryptable:
            code = input_code()

            output_message = create_encryption(output_message)
            encrypt_image(output_message)
            sleep(4000)
            display.show(Image.ARROW_W)
            sleep(1000)
            display.show(int(message_sender) + 1)
            reset_microbit_time = True
        else:
            sleep(4000)
            display.show(Image.ARROW_W)
            sleep(1000)
            display.show(int(message_sender) + 1)
            reset_microbit_time = True

    if reset_microbit_time:
        sleep(2000)
        display.clear()
        display.show(int(id_number) + 1)
        output_message = []
        code = []
        wrong_message = False
        code_string = ""
        message_sender = 0
        packed_received_image = []
        message_complete = False
        last_recorded_message = time.ticks_ms()
        reset_microbit_time = False

    if not known and time.ticks_ms() - last_known_ping > 1000:
        send_message("hello")
        last_known_ping = time.ticks_ms()

    if not known:
        show_inner_dot_animation()
        continue

    # When starting a new message
    if both_buttons_pressed():
        output_message = []
        code = []
        display.show(
            Image("99999:" "99099:" "90909:" "90009:" "99999")
        )  # show envelope image
        sleep(1000)
        display.show(Image(get_image(0)))
        choosing_content = True
        reset_button_states()

    while choosing_content:
        check_radio()

        if both_buttons_pressed():
            output_message = [[], [], [], [], []]
            selected_image = get_image_matrix(message_number)
            for i in range(5):
                for j in range(5):
                    output_message[i].append(selected_image[i][j])
            if encryptable:
                display.show(Image("00000:" "09000:" "90999:" "09009:" "00000"))
                sleep(1000)
                display.clear()
                encrypting_message = True
                choosing_content = False
            elif allow_recipient:
                display.show(Image.ARROW_E)
                sleep(1000)
                known_recipient_list = set_recipients()
                display.show(known_recipient_list[0] + 1)
                choosing_recipient = True
                choosing_content = False
            else:
                sending_message = True
                choosing_content = False

            reset_button_states()
            break

        if button_a_was_released():
            image_count = len(led_images) or 1
            message_number = (message_number - 1) % image_count

        if button_b_was_released():
            image_count = len(led_images) or 1
            message_number = (message_number + 1) % image_count

        display.show(Image(get_image(message_number)))

    while encrypting_message:
        check_radio()
        code = (
            [str(random.randint(0, 1)) for _ in range(5)]
            if auto_encryptable
            else input_code()
        )

        random_encrypt_animation()
        output_message = create_encryption(output_message)
        display.clear()
        display.show(Image(get_image(message_number)))
        encrypt_image(output_message)
        code_string = "".join(code)
        code = []
        ready_to_send = True

        while ready_to_send:
            check_radio()

            if both_buttons_pressed():
                if allow_recipient:
                    display.show(Image.ARROW_E)
                    sleep(1000)
                    known_recipient_list = set_recipients()
                    display.show(known_recipient_list[0] + 1)
                    choosing_recipient = True
                else:
                    sending_message = True
                encrypting_message = False
                ready_to_send = False

                reset_button_states()
                break

    while choosing_recipient:
        check_radio()

        if both_buttons_pressed():
            sending_message = True
            choosing_recipient = False

            reset_button_states()
            break

        if button_a_was_released():
            recipient_index = (
                len(known_recipient_list) - 1
                if recipient_index == 0
                else recipient_index - 1
            )

        if button_b_was_released():
            recipient_index = (
                0
                if recipient_index == len(known_recipient_list) - 1
                else recipient_index + 1
            )

        display.show(known_recipient_list[recipient_index] + 1)

    while sending_message:
        send_animation()
        sleep(500)

        message_recipient = (
            str(known_recipient_list[recipient_index]) if allow_recipient else "-1"
        )
        send_message(
            "send_"
            + message_recipient
            + "_"
            + str(pack_image(output_message))
            + ("_" + code_string if encryptable else "")
        )

        recipient_index = 0
        message_number = 0
        display.show(int(id_number) + 1)
        sending_message = False
