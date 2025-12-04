import streamlit as st
from PIL import Image, ImageDraw, ImageFilter
import io
import zipfile

# === SET PAGE CONFIG FIRST ===
st.set_page_config(
    page_title="Graphics Generator",   # title in browser tab
    page_icon="🖼️",                     # emoji or image path
    layout="centered",                  # "centered" or "wide"
    initial_sidebar_state="expanded"    # "collapsed", "expanded", "auto"
)

# ==== DEFAULT CONFIG (shadow fixed) ====
SHADOW_OFFSET = (15, 15)
SHADOW_BLUR = 10
SHADOW_OPACITY = 120

TARGET_BG_SIZE = (3840, 2160)  # Fixed background size

# ==== FUNCTIONS ====

def resize_proportional(img: Image.Image, max_width: int, max_height: int) -> Image.Image:
    orig_w, orig_h = img.size
    ratio = min(max_width / orig_w, max_height / orig_h)
    return img.resize((int(orig_w * ratio), int(orig_h * ratio)), Image.Resampling.LANCZOS)


def add_rounded_border(img: Image.Image, border_size: int, corner_radius: int, border_color="white") -> Image.Image:
    new_w = img.width + 2 * border_size
    new_h = img.height + 2 * border_size
    canvas = Image.new("RGBA", (new_w, new_h), (0, 0, 0, 0))

    border_mask = Image.new("L", (new_w, new_h), 0)
    draw = ImageDraw.Draw(border_mask)
    draw.rounded_rectangle([0, 0, new_w, new_h], radius=corner_radius + border_size, fill=255)
    border_img = Image.new("RGBA", (new_w, new_h), border_color)
    canvas.paste(border_img, (0, 0), border_mask)

    inner_mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(inner_mask)
    draw.rounded_rectangle([0, 0, img.width, img.height], radius=corner_radius, fill=255)
    canvas.paste(img, (border_size, border_size), inner_mask)

    return canvas


def add_shadow(background: Image.Image, img: Image.Image,
               offset=SHADOW_OFFSET, blur_radius=SHADOW_BLUR,
               opacity=SHADOW_OPACITY) -> Image.Image:

    shadow_layer = Image.new("RGBA", background.size, (0, 0, 0, 0))

    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle(
        [0, 0, img.width, img.height],
        radius=st.session_state.get('corner_radius', 50) + st.session_state.get('border_size', 20),
        fill=opacity
    )

    shadow_position = (
        (background.width - img.width) // 2 + offset[0],
        (background.height - img.height) // 2 + offset[1]
    )

    shadow_layer.paste(Image.new("RGBA", img.size, (0, 0, 0, opacity)), shadow_position, mask)
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(blur_radius))

    return Image.alpha_composite(background, shadow_layer)


# ==== STREAMLIT UI ====

st.title("🖼️ Graphics Generator")

st.markdown("""
This application allows you to upload screenshots and turn them into graphics you could use for video's.  
It automatically resizes your screenshots, adds a rounded border with a shadow, and places them on your background to create polished graphics.  

**How it works:**
1. Upload a background image.
2. Upload one or more screenshots (PNG or JPG and make sure they are cropped).  
3. Optionally: Adjust settings on the sidebar: Max Width, Max Height, Border Size, Corner Radius, and Border Color.  
4. Click the **Generate Graphics** button to process your images.  
5. Preview the results and download them all at once as a ZIP file.  

**Contact:** If the application stops working, please reach out to `max@globalfan.tv.'
""")

# Sidebar controls
st.sidebar.header("Settings")
max_width = st.sidebar.slider("Max Width", 100, 6000, 3200)
max_height = st.sidebar.slider("Max Height", 100, 4000, 1800)
border_size = st.sidebar.slider("Border Size", 0, 200, 20)
corner_radius = st.sidebar.slider("Corner Radius", 0, 200, 50)
border_color = st.sidebar.color_picker("Border Color", "#FFFFFF")

# Save values in session state for shadow function
st.session_state['border_size'] = border_size
st.session_state['corner_radius'] = corner_radius

# File uploads
uploaded_bg = st.file_uploader("Upload Background Image", type=["png", "jpg", "jpeg"])
uploaded_images = st.file_uploader("Upload Screenshots", type=["png", "jpg", "jpeg"], accept_multiple_files=True)

# ==== FIXED 3840x2160 BACKGROUND ====
if uploaded_bg:
    background = Image.open(uploaded_bg).convert("RGBA")
    # Resize to fixed 3840x2160
    background = background.resize(TARGET_BG_SIZE, Image.Resampling.LANCZOS)
else:
    background = Image.new("RGBA", TARGET_BG_SIZE, (255, 255, 255, 255))

# ==== Style the Generate Images button ====
st.markdown("""
<style>
div.stButton > button:first-child {
    background-color: #1E90FF;
    color: white;
    height: 50px;
    width: 220px;
    border-radius: 8px;
    font-size: 16px;
    font-weight: bold;
}
div.stButton > button:first-child:hover {
    background-color: #187bcd;
    color: white;
}
</style>
""", unsafe_allow_html=True)

# Run button
if st.button("Generate Graphics"):
    if not uploaded_images:
        st.warning("Please upload at least one screenshot!")
    else:
        processed_images = []

        for uploaded_img in uploaded_images:
            img = Image.open(uploaded_img).convert("RGBA")

            # Process
            img = resize_proportional(img, max_width, max_height)
            img_rounded = add_rounded_border(img, border_size, corner_radius, border_color)

            bg_copy = background.copy()
            bg_copy = add_shadow(bg_copy, img_rounded)

            x = (bg_copy.width - img_rounded.width) // 2
            y = (bg_copy.height - img_rounded.height) // 2
            bg_copy.paste(img_rounded, (x, y), img_rounded)

            st.image(bg_copy, caption=f"Generated: {uploaded_img.name}")
            processed_images.append((uploaded_img.name, bg_copy))

        # Download all as ZIP
        if processed_images:
            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, "w") as zip_file:
                for filename, image in processed_images:
                    img_bytes = io.BytesIO()
                    image.save(img_bytes, format="PNG")
                    zip_file.writestr(f"{filename}_final.png", img_bytes.getvalue())

            st.download_button(
                label="⬇️ Download All as ZIP",
                data=zip_buffer.getvalue(),
                file_name="generated_graphics.zip",
                mime="application/zip"
            )
