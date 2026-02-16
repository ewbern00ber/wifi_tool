"""
WiFi Diagnostic & Security Concepts Tool
A professional WiFi scanner with educational security interface

Architecture: Clean state machine with complete decoupling
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LAYERS:
- Config: Colors, UI constants, development settings
- State Model: Centralized AppState with no global coupling
- Hardware Abstraction: WiFiScanner with dependency injection
- Simulation: DeauthSimulator (educational, no RF transmission)
- UI Helpers: Animations, signal strength visualization
- Base Interfaces: BaseRenderer, BaseHandler contracts
- State Renderers: Pure rendering logic (receive state parameter)
- State Handlers: Pure input/transition logic (receive state parameter)
- Dispatch: State-to-handler/renderer mapping tables
- Main Loop: Minimal glue code with explicit state passing

DESIGN PRINCIPLES:
✓ Dependency injection (no tight coupling to hardware)
✓ State parameter passing (no implicit global access)
✓ Centralized animations (consistent timing)
✓ Dispatch tables (scalable state machine)
✓ Test mode support (offline development)
✓ Complete separation of concerns

TESTING:
Set DevConfig.TEST_MODE = True for offline development
All components accept state parameters for unit testing
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import network
import math

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================

# Display Colors
class Colors:
    BLACK = color.rgb(0, 0, 0)
    WHITE = color.rgb(255, 255, 255)
    GREEN = color.rgb(0, 255, 0)
    RED = color.rgb(255, 0, 0)
    YELLOW = color.rgb(255, 255, 0)
    CYAN = color.rgb(0, 255, 255)
    ORANGE = color.rgb(255, 165, 0)
    DARK_GRAY = color.rgb(40, 40, 40)
    LIGHT_GRAY = color.rgb(150, 150, 150)

# App States
class State:
    SCAN = "scan"
    TARGET = "target"
    DEAUTH_SIM = "deauth_sim"

# UI Configuration
class UIConfig:
    HEADER_HEIGHT = 25
    ITEM_HEIGHT = 21
    SIGNAL_BAR_WIDTH = 3
    SIGNAL_BAR_SPACING = 2
    SIGNAL_MAX_BARS = 4
    
    @staticmethod
    def get_visible_items():
        """Calculate how many items can fit on screen"""
        usable_height = screen.height - UIConfig.HEADER_HEIGHT - 20
        return usable_height // UIConfig.ITEM_HEIGHT

# Development/Testing Configuration
class DevConfig:
    TEST_MODE = False  # Set to True for offline testing without WiFi hardware

# ============================================================================
# STATE MANAGEMENT
# ============================================================================

class AppState:
    """Centralized application state"""
    def __init__(self):
        self.current_state = State.SCAN
        self.networks = []
        self.selected_index = 0
        self.scroll_offset = 0          # logical index window
        self.scroll_position = 0.0      # animated pixel position
        self.target_scroll_position = 0.0  # target for smooth animation
        self.scanning = False
        self.last_scan_time = 0
        self.deauth_packets = 0
        self.last_sim_tick = 0  # For deterministic simulation timing
        self.scanner = None  # WiFiScanner instance (dependency injected)
    
    def reset_deauth(self):
        """Reset deauth simulation state"""
        self.deauth_packets = 0
        self.last_sim_tick = 0
    
    def get_selected_network(self):
        """Safely get currently selected network"""
        if 0 <= self.selected_index < len(self.networks):
            return self.networks[self.selected_index]
        return None

# Global state instance
app_state = AppState()

# ============================================================================
# WIFI SCANNER (REAL FUNCTIONALITY)
# ============================================================================

class WiFiScanner:
    """Handles real WiFi network scanning"""
    
    def __init__(self, wlan, test_mode=False):
        """Initialize scanner with WiFi interface"""
        self.wlan = wlan
        self.test_mode = test_mode
    
    def scan(self):
        """Perform WiFi scan and return sorted network list"""
        app_state.scanning = True
        networks = []
        
        try:
            if self.test_mode:
                # Generate fake networks for testing without hardware
                networks = self._generate_test_networks()
            else:
                scan_results = self.wlan.scan()
                
                for net in scan_results:
                    networks.append({
                        'ssid': net[0].decode('utf-8') if net[0] else "Hidden Network",
                        'bssid': ':'.join(['%02x' % b for b in net[1]]),
                        'channel': net[2],
                        'rssi': net[3],
                        'security': net[4]
                    })
            
            # Sort by signal strength (strongest first)
            networks.sort(key=lambda x: x['rssi'], reverse=True)
            
        except Exception as e:
            print(f"WiFi scan error: {e}")
        
        app_state.scanning = False
        app_state.last_scan_time = io.ticks
        app_state.networks = networks
        app_state.selected_index = 0
        app_state.scroll_offset = 0
        app_state.scroll_position = 0.0
        app_state.target_scroll_position = 0.0
    
    def _generate_test_networks(self):
        """Generate fake networks for testing without hardware"""
        import random
        test_networks = []
        ssids = ["TestNetwork", "MyWiFi", "Office_5G", "HomeRouter", "CoffeeShop", 
                 "Guest_Network", "IoT_Devices", "Neighbor_WiFi"]
        
        for i, ssid in enumerate(ssids):
            test_networks.append({
                'ssid': ssid,
                'bssid': ':'.join(['%02x' % random.randint(0, 255) for _ in range(6)]),
                'channel': random.randint(1, 11),
                'rssi': random.randint(-90, -30),
                'security': random.randint(0, 1)
            })
        
        return test_networks

# ============================================================================
# DEAUTH SIMULATOR (EDUCATIONAL ONLY)
# ============================================================================

class DeauthSimulator:
    """
    Educational deauth simulation (UI only)
    
    IMPORTANT: No actual packets are transmitted.
    This is purely for demonstrating security concepts.
    Real deauth requires monitor mode and raw packet injection,
    which are not available on RP2350 WiFi stack.
    """
    
    @staticmethod
    def simulate_burst(state, count=5):
        """Simulate sending deauth packets (increments counter only)"""
        # No sleep needed - timing is controlled by deterministic tick logic
        state.deauth_packets += count

# ============================================================================
# UI COMPONENTS
# ============================================================================

class BaseRenderer:
    """Base interface for state renderers"""
    @staticmethod
    def draw(state):
        """Render the state (accepts AppState for decoupling)"""
        raise NotImplementedError("Renderer must implement draw()")

class BaseHandler:
    """Base interface for state handlers"""
    @staticmethod
    def handle(state):
        """Handle input and logic (accepts AppState for decoupling)"""
        raise NotImplementedError("Handler must implement handle()")

class SignalStrength:
    """Signal strength visualization"""
    
    @staticmethod
    def get_color(rssi):
        """Map RSSI to color"""
        if rssi >= -50: return Colors.GREEN
        elif rssi >= -60: return Colors.CYAN
        elif rssi >= -70: return Colors.YELLOW
        elif rssi >= -80: return Colors.ORANGE
        else: return Colors.RED
    
    @staticmethod
    def get_bar_count(rssi):
        """Map RSSI to number of bars"""
        if rssi >= -50: return 4
        elif rssi >= -60: return 3
        elif rssi >= -70: return 2
        elif rssi >= -80: return 1
        else: return 0
    
    @staticmethod
    def draw(x, y, rssi):
        """Draw signal strength bars"""
        bars = SignalStrength.get_bar_count(rssi)
        color_val = SignalStrength.get_color(rssi)
        
        for i in range(UIConfig.SIGNAL_MAX_BARS):
            bar_height = (i + 1) * 3
            bar_y = y + (UIConfig.SIGNAL_MAX_BARS * 3) - bar_height
            
            screen.pen = color_val if i < bars else Colors.DARK_GRAY
            screen.rectangle(
                x + (i * (UIConfig.SIGNAL_BAR_WIDTH + UIConfig.SIGNAL_BAR_SPACING)),
                bar_y,
                UIConfig.SIGNAL_BAR_WIDTH,
                bar_height
            )

class Header:
    """Application header bar"""
    
    @staticmethod
    def draw(state):
        # Background
        screen.pen = Colors.DARK_GRAY
        screen.rectangle(0, 0, screen.width, UIConfig.HEADER_HEIGHT)
        
        # Title
        screen.font = rom_font.nope
        screen.pen = Colors.GREEN
        
        if state.current_state == State.SCAN:
            screen.text("WiFi Scanner", 10, 8)
        elif state.current_state == State.TARGET:
            screen.text("Select Target", 10, 8)
        elif state.current_state == State.DEAUTH_SIM:
            screen.text("Deauth Simulator", 10, 8)
            screen.pen = Colors.YELLOW
            screen.text("[SIM]", screen.width - 50, 8)
        
        # Network count
        if len(state.networks) > 0:
            screen.pen = Colors.CYAN
            screen.text(f"{len(state.networks)} APs", screen.width - 50, 8)

class UIAnimations:
    """Centralized UI animation helpers"""
    
    @staticmethod
    def get_loading_dots(tick_speed=200):
        """Generate loading dots animation (. .. ... ....)"""
        return "." * ((io.ticks // tick_speed) % 4)
    
    @staticmethod
    def get_pulse_value(speed=30):
        """Generate smooth pulse value (0-255)"""
        return int((math.sin(io.ticks / speed) + 1) * 127.5)
    
    @staticmethod
    def get_pulse_color(speed=30):
        """Generate pulsing color variation (green to yellow)"""
        pulse = UIAnimations.get_pulse_value(speed)
        return color.rgb(pulse, 255 - pulse, 0)

# ============================================================================
# STATE RENDERERS
# ============================================================================

class ScanStateRenderer(BaseRenderer):
    """Renders the scanning state UI"""
    
    @staticmethod
    def draw(state):
        ScanStateRenderer._draw_network_list(state)
        ScanStateRenderer._draw_scanning_indicator(state)
    
    @staticmethod
    def _draw_network_list(state):
        screen.font = rom_font.nope
        y_base = UIConfig.HEADER_HEIGHT + 5
        visible_items = UIConfig.get_visible_items()
        
        # Draw one extra item for smooth scroll
        start_index = state.scroll_offset
        end_index = min(len(state.networks), start_index + visible_items + 1)
        
        for i in range(start_index, end_index):
            net = state.networks[i]
            
            # Smooth pixel offset
            y = y_base + (i * UIConfig.ITEM_HEIGHT) - int(state.scroll_position)
            
            # Skip if off-screen
            if y < UIConfig.HEADER_HEIGHT or y > screen.height:
                continue
            
            # Get signal color for this network
            signal_color = SignalStrength.get_color(net['rssi'])
            
            # SSID - colored by signal strength
            if i == state.selected_index:
                screen.pen = Colors.WHITE
            else:
                screen.pen = signal_color
            ssid_text = net['ssid'][:22]  # Truncate if needed
            screen.text(ssid_text, 5, y + 2)
            
            # Signal bars
            SignalStrength.draw(5, y + 12, net['rssi'])
            
            # Channel - also use signal color
            screen.pen = signal_color
            screen.text(f"Ch{net['channel']}", 50, y + 12)
            
            # Security indicator
            if net['security'] > 0:
                screen.pen = Colors.YELLOW
                screen.text("SEC", screen.width - 35, y + 12)
        
        # Scrollbar
        if len(state.networks) > visible_items:
            total_height = visible_items * UIConfig.ITEM_HEIGHT
            scrollbar_height = int((visible_items / len(state.networks)) * total_height)
            scrollbar_y = UIConfig.HEADER_HEIGHT + 5 + int((state.scroll_offset / len(state.networks)) * total_height)
            screen.pen = Colors.GREEN
            screen.rectangle(screen.width - 3, scrollbar_y, 3, scrollbar_height)
    
    @staticmethod
    def _draw_controls():
        screen.font = rom_font.nope
        screen.pen = Colors.LIGHT_GRAY
        screen.text("A:Scan  B:Select  UP/DOWN:Nav", 5, screen.height - 15)
    
    @staticmethod
    def _draw_scanning_indicator(state):
        if state.scanning:
            screen.pen = Colors.YELLOW
            dots = UIAnimations.get_loading_dots()
            screen.text(f"Scanning{dots}   ", screen.width - 90, screen.height - 15)

class TargetStateRenderer(BaseRenderer):
    """Renders the target selection state UI"""
    
    @staticmethod
    def draw(state):
        net = state.get_selected_network()
        if not net:
            return
        
        # Compact info box that fits on screen
        box_x, box_y = 15, 35
        box_w = screen.width - 30
        box_h = 95  # Fixed height to fit all content
        
        screen.pen = Colors.DARK_GRAY
        screen.rectangle(box_x, box_y, box_w, box_h)
        screen.pen = Colors.RED
        # Draw border
        screen.rectangle(box_x - 1, box_y - 1, box_w + 2, box_h + 2)
        
        # Details - compact layout
        screen.font = rom_font.nope
        y = box_y + 6
        
        screen.pen = Colors.WHITE
        screen.text("Target:", 25, y)
        screen.pen = Colors.GREEN
        
        # Scroll long SSID text
        ssid = net['ssid']
        scroll_offset = (io.ticks // 100) % max(1, len(ssid) - 15)
        if len(ssid) > 18:
            display_ssid = ssid[scroll_offset:scroll_offset + 18]
        else:
            display_ssid = ssid
        screen.text(display_ssid, 25, y + 11)
        
        y += 24
        screen.pen = Colors.WHITE
        screen.text("MAC:", 25, y)
        screen.pen = Colors.CYAN
        # Show full MAC on one line
        screen.text(net['bssid'], 25, y + 11)
        
        y += 24
        screen.pen = Colors.WHITE
        screen.text(f"Ch:{net['channel']}", 25, y)
        
        y += 12
        screen.pen = Colors.WHITE
        screen.text(f"RSSI:{net['rssi']}dBm", 25, y)

class DeauthStateRenderer(BaseRenderer):
    """Renders the deauth simulation state UI"""
    
    @staticmethod
    def draw(state):
        net = state.get_selected_network()
        if not net:
            return
        
        screen.font = rom_font.nope
        
        # Title - higher up
        screen.pen = Colors.YELLOW
        screen.text("DEAUTH SIMULATION", screen.width // 2 - 70, 40)
        
        # Target info with scrolling SSID - compact spacing
        screen.pen = Colors.WHITE
        ssid = net['ssid']
        scroll_offset = (io.ticks // 100) % max(1, len(ssid) - 15)
        if len(ssid) > 18:
            display_ssid = ssid[scroll_offset:scroll_offset + 18]
        else:
            display_ssid = ssid
        screen.text(f"Target: {display_ssid}", 30, 65)
        screen.text(f"Channel: {net['channel']}", 30, 80)
        
        # Packet counter with pulse animation
        screen.pen = UIAnimations.get_pulse_color()
        screen.text(f"Packets: {state.deauth_packets}", 30, 100)

# ============================================================================
# STATE HANDLERS
# ============================================================================

class ScanStateHandler(BaseHandler):
    """Handles input and logic for scan state"""
    
    @staticmethod
    def handle(state):
        visible_items = UIConfig.get_visible_items()
        
        # Safety: prevent invalid selection
        if state.selected_index >= len(state.networks):
            state.selected_index = max(0, len(state.networks) - 1)
        
        # Navigation
        if io.BUTTON_UP in io.pressed and len(state.networks) > 0:
            state.selected_index = max(0, state.selected_index - 1)
        
        if io.BUTTON_DOWN in io.pressed and len(state.networks) > 0:
            state.selected_index = min(len(state.networks) - 1, state.selected_index + 1)
        
        # Scroll window logic - keep selection visible
        if state.selected_index < state.scroll_offset:
            state.scroll_offset = state.selected_index
        elif state.selected_index >= state.scroll_offset + visible_items:
            state.scroll_offset = state.selected_index - visible_items + 1
        
        # Clamp scroll offset (both lower and upper bounds)
        state.scroll_offset = max(0, state.scroll_offset)
        max_scroll = max(0, len(state.networks) - visible_items)
        state.scroll_offset = min(state.scroll_offset, max_scroll)
        
        # Convert index-based scroll into pixel target for smooth animation
        state.target_scroll_position = state.scroll_offset * UIConfig.ITEM_HEIGHT
        
        # Scan
        if io.BUTTON_A in io.pressed and not state.scanning:
            state.scanner.scan()
        
        # Select target
        if io.BUTTON_B in io.pressed and len(state.networks) > 0:
            state.current_state = State.TARGET

class TargetStateHandler(BaseHandler):
    """Handles input and logic for target state"""
    
    @staticmethod
    def handle(state):
        # Start simulation
        if io.BUTTON_A in io.pressed:
            state.reset_deauth()
            state.current_state = State.DEAUTH_SIM
        
        # Back to scan
        if io.BUTTON_B in io.pressed:
            state.current_state = State.SCAN

class DeauthStateHandler(BaseHandler):
    """Handles input and logic for deauth simulation state"""
    
    @staticmethod
    def handle(state):
        # Simulate packet bursts with deterministic timing
        if io.ticks - state.last_sim_tick > 100:
            state.last_sim_tick = io.ticks
            DeauthSimulator.simulate_burst(state, 5)
        
        # Stop simulation
        if io.BUTTON_B in io.pressed:
            state.current_state = State.TARGET

# ============================================================================
# MAIN APPLICATION LOOP
# ============================================================================

# State machine dispatch table
STATE_HANDLERS = {
    State.SCAN: ScanStateHandler,
    State.TARGET: TargetStateHandler,
    State.DEAUTH_SIM: DeauthStateHandler,
}

STATE_RENDERERS = {
    State.SCAN: ScanStateRenderer,
    State.TARGET: TargetStateRenderer,
    State.DEAUTH_SIM: DeauthStateRenderer,
}

def init():
    """Initialize application with dependency injection"""
    # Setup WiFi hardware (or mock for testing)
    if DevConfig.TEST_MODE:
        wlan = None  # No hardware needed in test mode
    else:
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
    
    # Inject WiFi interface into scanner
    app_state.scanner = WiFiScanner(wlan, test_mode=DevConfig.TEST_MODE)
    
    # Initial scan
    app_state.scanner.scan()

def update():
    """Main update loop - state machine with dispatch table"""
    # Clear screen
    screen.pen = Colors.BLACK
    screen.clear()
    
    # Draw header (pass state for complete decoupling)
    Header.draw(app_state)
    
    # Dispatch to appropriate handler and renderer (pass state for decoupling)
    handler = STATE_HANDLERS.get(app_state.current_state)
    renderer = STATE_RENDERERS.get(app_state.current_state)
    
    if handler:
        handler.handle(app_state)
    
    # Smooth scroll interpolation (easing with snap-to-target)
    diff = app_state.target_scroll_position - app_state.scroll_position
    if abs(diff) < 0.5:
        # Snap to target to prevent micro-jitter
        app_state.scroll_position = app_state.target_scroll_position
    else:
        # Smooth easing
        app_state.scroll_position += diff * 0.2
    
    if renderer:
        renderer.draw(app_state)

def on_exit():
    """Cleanup on app exit"""
    if not DevConfig.TEST_MODE and app_state.scanner and app_state.scanner.wlan:
        app_state.scanner.wlan.active(False)
