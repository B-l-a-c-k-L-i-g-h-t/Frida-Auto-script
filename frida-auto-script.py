import sys
import subprocess

def check_and_install_packages():
    """Check if required packages are installed and install them if missing"""
    required_packages = ['requests']
    
    print("🔍 Checking required packages...")
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package} is already installed")
        except ImportError:
            print(f"❌ {package} not found. Installing...")
            try:
                subprocess.check_call([sys.executable, "-m", "pip", "install", package], 
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print(f"✅ {package} installed successfully")
            except subprocess.CalledProcessError:
                print(f"❌ Failed to install {package}")
                sys.exit(1)

def main():
    """Main function that controls the entire execution flow"""
    # First: Check and install required packages
    check_and_install_packages()
    
    # Second: Import all required modules (after ensuring they exist)
    import requests
    import lzma
    import re
    import os

    # Third: Define all classes and helper functions
    class Colors:
        RED = '\033[91m'
        GREEN = '\033[92m'
        YELLOW = '\033[93m'
        BLUE = '\033[94m'
        MAGENTA = '\033[95m'
        CYAN = '\033[96m'
        WHITE = '\033[97m'
        BOLD = '\033[1m'
        UNDERLINE = '\033[4m'
        END = '\033[0m'

    def print_status(msg, emoji="🔄"):
        print(f"{Colors.BLUE}{emoji} {msg}{Colors.END}")

    def print_success(msg, emoji="✅"):
        print(f"{Colors.GREEN}{emoji} {msg}{Colors.END}")

    def print_error(msg, emoji="❌"):
        print(f"{Colors.RED}{emoji} {msg}{Colors.END}")

    def print_warning(msg, emoji="⚠️"):
        print(f"{Colors.YELLOW}{emoji} {msg}{Colors.END}")

    def print_info(msg, emoji="ℹ️"):
        print(f"{Colors.CYAN}{emoji} {msg}{Colors.END}")

    def print_step(msg, emoji="🚀"):
        print(f"{Colors.MAGENTA}{emoji} {msg}{Colors.END}")

    def setup_frida():
        """Main Frida setup function"""
        def adb(cmd):
            r = subprocess.run(["adb"] + cmd, capture_output=True, text=True)
            return r.stdout.strip()

        print_step("Starting Frida Server Setup...", "🔧")

        # Check ADB
        try:
            print_status("Checking ADB...", "📱")
            adb(["version"])
        except FileNotFoundError:
            print_error("ADB not found.")
            print_warning("Please install ADB and ensure it's in your PATH")
            print_info("Download from: https://developer.android.com/studio/releases/platform-tools")
            sys.exit(1)

        # Check device
        print_status("Checking connected devices...", "🔍")
        devices = adb(["devices"]).splitlines()
        if not any("device" in d and not d.startswith("List") for d in devices):
            print_error("No device connected.")
            print_warning(" Please connect an Android device with USB debugging enabled")
            sys.exit(1)

        # Detect architecture
        print_status("Detecting device architecture...", "🔍")
        arch = adb(["shell", "getprop", "ro.product.cpu.abilist"]).split(",")[0] or \
               adb(["shell", "getprop", "ro.product.cpu.abi"])
        if not arch:
            print_error("Cannot detect architecture.")
            sys.exit(1)
        print_info(f" Architecture: {arch}", "🏗️")

        # Get latest Frida release
        print_status("Fetching latest Frida release...", "🌐")
        try:
            release = requests.get("https://api.github.com/repos/frida/frida/releases/latest").json()
        except Exception as e:
            print_error(f"Failed to fetch Frida release: {e}")
            sys.exit(1)

        # Find and download correct Frida server
        for asset in release.get("assets", []):
            m = re.match(rf"frida-server-(\d+\.\d+\.\d+)-android-{arch}\.xz", asset["name"])
            if m:
                version = m.group(1)
                url = asset["browser_download_url"]

                print_info(f"Frida version: {version}", "📦")
                print_status(f" Downloading: {asset['name']}", "⬇️")

                xz_file = asset["name"]
                bin_file = "frida-server"

                try:
                    # Download .xz file
                    with open(xz_file, "wb") as f:
                        response = requests.get(url)
                        response.raise_for_status()
                        f.write(response.content)

                    print_status("Extracting...", "📂")
                    with lzma.open(xz_file) as xz_f:
                        data = xz_f.read()

                    # Write extracted binary as "frida-server"
                    with open(bin_file, "wb") as f:
                        f.write(data)

                    # Remove .xz file
                    os.remove(xz_file)

                    print_status("Pushing to device...", "📤")
                    adb(["push", bin_file, "/data/local/tmp/"])
                    adb(["shell", "chmod", "755", "/data/local/tmp/frida-server"])

                    print_success("Frida server setup completed!", "🎉")
                    print_info("Frida server is ready at: /data/local/tmp/frida-server", "📍")
                    
                    print_step("To start Frida server, run:", "💡")
                    print(f"{Colors.BOLD}adb shell /data/local/tmp/frida-server &{Colors.END}")
                    
                    # Clean up local file
                    if os.path.exists(bin_file):
                        os.remove(bin_file)
                        print_info("Cleaned up local files", "🧹")
                    
                    return

                except Exception as e:
                    print_error(f"Error during setup: {e}")
                    # Clean up on error
                    if os.path.exists(xz_file):
                        os.remove(xz_file)
                    if os.path.exists(bin_file):
                        os.remove(bin_file)
                    sys.exit(1)

        print_error(f"No Frida server found for architecture: {arch}", "😔")
        print_warning("Available Android assets:")
        for asset in release.get("assets", []):
            if "android" in asset["name"]:
                print(f"  - {asset['name']}")

    # Fourth: Execute the main setup function
    setup_frida()

if __name__ == "__main__":
    main()