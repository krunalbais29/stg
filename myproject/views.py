from django.http import HttpResponse, HttpResponseServerError
from django.shortcuts import render
from django.core.mail import send_mail

from PIL import Image
from PIL.PngImagePlugin import PngInfo
import numpy as np
import math
import base64

from Crypto.Random import get_random_bytes

from .AES import encrypt_message, decrypt_message
from .stego import Steganography


def home(request):
    return render(request, "index.html")


def main(request):
    return render(request, "index.html")


def img_enc(request):
    return render(request, "img_enc.html")


def img_dec(request):
    return render(request, "img_dec.html")

def rough(request):
    return render(request, "rough.html")


# Convert bitstring to bytes
def bitstring_to_bytes(s):
    return int(s, 2).to_bytes((len(s) + 7) // 8, byteorder='big')


# Convert text to bits
def text_to_bits(text):
    bits = bin(int.from_bytes(text.encode(), 'big'))[2:]
    return bits.zfill(8 * ((len(bits) + 7) // 8))


# -------------------------------------------------------------
# 🔐 IMAGE ENCRYPT + STEGO
# -------------------------------------------------------------
def img_stg(request):
    if request.method == 'POST':
        image = request.FILES.get('image')
        message = request.POST.get('message')
        email = request.POST.get('email')

        if not image or not message or not email:
            return HttpResponse("Missing data")

        try:
            # Generate AES Key
            encryption_key = get_random_bytes(16)
            encoded_key = base64.b64encode(encryption_key).decode()

            # Encrypt message
            encrypted_msg = encrypt_message(message.encode(), encryption_key)

            # Ensure encrypted_msg is bytes (some AES helpers return str)
            if isinstance(encrypted_msg, str):
                encrypted_msg = encrypted_msg.encode('utf-8')

            # Load image (ensure we work with PNG/RGBA)
            img = Image.open(image)
            alpha_img = img.convert("RGBA")
            imgnp = np.array(alpha_img)  # dtype should be uint8

            msg_len = len(encrypted_msg)  # number of bytes to embed
            max_capacity = (len(imgnp) * len(imgnp[0]) * 4) // 8

            if msg_len > max_capacity:
                return HttpResponse("Message too large to hide in this image.")

            x_axis = min(len(imgnp[0]), msg_len * 2)
            y_axis = math.ceil(msg_len * 2 / len(imgnp[0]))

            index = 0
            # We'll use an explicit mask (254) to avoid Python negative integer issues
            mask = 254  # 0b11111110

            for row in range(y_axis):
                if index >= msg_len:
                    break
                for col in range(0, x_axis, 2):
                    if index >= msg_len:
                        break

                    # take two adjacent pixels
                    px0 = imgnp[row][col]
                    px1 = imgnp[row][col + 1]
                    px = [px0, px1]

                    # get the byte to hide
                    byte_val = int(encrypted_msg[index])  # 0..255
                    binary = bin(byte_val)[2:].zfill(8)

                    # for each pixel (two pixels => 2 * 4 channels)
                    for i in range(len(px)):
                        # extract channels as ints first
                        b = int(px[i][0])
                        g = int(px[i][1])
                        r = int(px[i][2])
                        a = int(px[i][3])

                        # compute bit positions (4 bits per pixel used)
                        # bit positions for this pixel: base + 0..3
                        base = 4 * i
                        bit_b = int(binary[0 + base])
                        bit_g = int(binary[1 + base])
                        bit_r = int(binary[2 + base])
                        bit_a = int(binary[3 + base])

                        # safely set LSB using mask 254 and OR with bit (0/1)
                        b = (b & mask) | bit_b
                        g = (g & mask) | bit_g
                        r = (r & mask) | bit_r
                        a = (a & mask) | bit_a

                        # write back as python ints (guaranteed 0..255)
                        imgnp[row][col + i] = [int(b), int(g), int(r), int(a)]

                    index += 1

            # Save output image
            out_img = Image.fromarray(imgnp, 'RGBA')

            metadata = PngInfo()
            metadata.add_text("StrLen", str(msg_len))

            out_img.save("hidden.png", pnginfo=metadata)

            # Email the AES Key (base64 encoded)
            send_mail(
                subject='Your AES Encryption Key',
                message=f'Here is your AES key:\n\n{encoded_key}',
                from_email='your_email_address',
                recipient_list=[email],
                fail_silently=False
            )

            with open('hidden.png', 'rb') as f:
                response = HttpResponse(f.read(), content_type='image/png')
                response['Content-Disposition'] = 'attachment; filename="hidden.png"'
                return response

        except Exception as e:
            return HttpResponseServerError(f"Error: {e}")

    return render(request, 'img_stg.html')


# -------------------------------------------------------------
# 🔍 IMAGE DECRYPT + STEGO REVERSE
# -------------------------------------------------------------
def reverse_img_stg(request):
    if request.method == 'POST':
        image = request.FILES.get('image')
        key = request.POST.get('key')

        try:
            img = Image.open(image)
            alpha_img = img.convert("RGBA")

            # read metadata written earlier; use img.info for PNG text chunks
            meta = img.info
            msg_len = int(meta.get('StrLen', 0))
            if msg_len <= 0:
                return HttpResponse("No embedded message length found in image metadata.")

            imgnp = np.array(alpha_img)

            x_axis = min(len(imgnp[0]), msg_len * 2)
            y_axis = math.ceil(msg_len * 2 / len(imgnp[0]))

            smsg = ""

            for row in range(y_axis):
                for col in range(0, x_axis, 2):
                    px0 = imgnp[row][col]
                    px1 = imgnp[row][col + 1]
                    px = [px0, px1]

                    for i in range(len(px)):
                        b = int(px[i][0])
                        g = int(px[i][1])
                        r = int(px[i][2])
                        a = int(px[i][3])

                        smsg += str(b & 1)
                        smsg += str(g & 1)
                        smsg += str(r & 1)
                        smsg += str(a & 1)

            # only first msg_len * 8 bits are relevant
            relevant_bits = smsg[: msg_len * 8]
            extracted_bytes = bitstring_to_bytes(relevant_bits)

            # decode key from base64
            decoded_key = base64.b64decode(key)

            decrypted_msg = decrypt_message(extracted_bytes, decoded_key)

            return render(request, 'reverse_img_stg.html', {'message': decrypted_msg})

        except Exception as e:
            return HttpResponseServerError(f'Error: {e}')

    return render(request, 'reverse_img_stg.html')


# -------------------------------------------------------------
# 🔐 IMAGE INSIDE IMAGE STEGO (MERGE)
# -------------------------------------------------------------
def img_enc(request):
    if request.method == 'POST':
        cov_image = request.FILES.get('cover_image')
        srt_image = request.FILES.get('secret_image')

        try:
            cov_img = Image.open(cov_image)
            srt_img = Image.open(srt_image)

            Steganography().merge(image1=cov_img, image2=srt_img).save("hidden.png")

            with open('hidden.png', 'rb') as f:
                response = HttpResponse(f.read(), content_type='image/png')
                response['Content-Disposition'] = 'attachment; filename="hidden.png"'
                return response

        except Exception as e:
            return HttpResponseServerError(f"Error: {e}")

    return render(request, 'img_enc.html')


# -------------------------------------------------------------
# 🔍 DECODE IMAGE INSIDE IMAGE
# -------------------------------------------------------------
def img_dec(request):
    if request.method == 'POST':
        de_image = request.FILES.get('decrypt_image')

        try:
            de_img = Image.open(de_image)
            Steganography().unmerge(image=de_img).save("true.png")

            with open('true.png', 'rb') as f:
                response = HttpResponse(f.read(), content_type='image/png')
                response['Content-Disposition'] = 'attachment; filename="true.png"'
                return response

        except Exception as e:
            return HttpResponseServerError(f"Error: {e}")

    return render(request, 'img_dec.html')
