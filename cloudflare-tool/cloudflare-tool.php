<?php
/**
 * Plugin Name: Cloudflare Tool
 * Plugin URI: https://your-site.com/cloudflare-tool
 * Description: Quản lý Domain, DNS, Redirect Cloudflare từ WordPress Admin
 * Version: 1.0.2
 * Author: Your Name
 * Author URI: https://your-site.com
 * License: GPL v2 or later
 * Text Domain: cloudflare-tool
 */

if (!defined('ABSPATH')) {
    exit; // Exit if accessed directly
}

// Dùng timestamp để force reload khi dev (có thể đổi về version cố định khi production)
// define('CF_TOOL_VERSION', time()); // Uncomment để force reload mỗi lần
define('CF_TOOL_VERSION', '1.0.2'); // Version cố định - tăng số này khi có thay đổi
define('CF_TOOL_PLUGIN_DIR', plugin_dir_path(__FILE__));
define('CF_TOOL_PLUGIN_URL', plugin_dir_url(__FILE__));

class CloudflareTool {
    
    public function __construct() {
        add_action('admin_menu', array($this, 'add_admin_menu'));
        add_action('admin_enqueue_scripts', array($this, 'enqueue_scripts'));
        add_action('wp_enqueue_scripts', array($this, 'enqueue_frontend_scripts'));
        
        // AJAX handlers (cả admin và frontend)
        add_action('wp_ajax_cf_tool_test_connection', array($this, 'ajax_test_connection'));
        add_action('wp_ajax_cf_tool_add_domains', array($this, 'ajax_add_domains'));
        add_action('wp_ajax_cf_tool_setup_dns', array($this, 'ajax_setup_dns'));
        add_action('wp_ajax_cf_tool_setup_redirect', array($this, 'ajax_setup_redirect'));
        add_action('wp_ajax_cf_tool_delete_redirect', array($this, 'ajax_delete_redirect'));
        add_action('wp_ajax_cf_tool_view_dns', array($this, 'ajax_view_dns'));
        add_action('wp_ajax_cf_tool_view_ns', array($this, 'ajax_view_ns'));
        add_action('wp_ajax_cf_tool_delete_domains', array($this, 'ajax_delete_domains'));
        
        // Frontend AJAX (cho non-logged-in users nếu cần)
        add_action('wp_ajax_nopriv_cf_tool_test_connection', array($this, 'ajax_test_connection'));
        add_action('wp_ajax_nopriv_cf_tool_add_domains', array($this, 'ajax_add_domains'));
        add_action('wp_ajax_nopriv_cf_tool_setup_dns', array($this, 'ajax_setup_dns'));
        add_action('wp_ajax_nopriv_cf_tool_setup_redirect', array($this, 'ajax_setup_redirect'));
        add_action('wp_ajax_nopriv_cf_tool_delete_redirect', array($this, 'ajax_delete_redirect'));
        add_action('wp_ajax_nopriv_cf_tool_view_dns', array($this, 'ajax_view_dns'));
        add_action('wp_ajax_nopriv_cf_tool_view_ns', array($this, 'ajax_view_ns'));
        add_action('wp_ajax_nopriv_cf_tool_delete_domains', array($this, 'ajax_delete_domains'));
        
        add_action('admin_init', array($this, 'register_settings'));
        
        // Shortcode để hiển thị trên frontend
        add_shortcode('cloudflare_tool', array($this, 'shortcode_frontend'));
    }
    
    public function register_settings() {
        register_setting('cf_tool_settings', 'cf_tool_email_1');
        register_setting('cf_tool_settings', 'cf_tool_token_1');
        register_setting('cf_tool_settings', 'cf_tool_email_2');
        register_setting('cf_tool_settings', 'cf_tool_token_2');
    }
    
    public function add_admin_menu() {
        add_menu_page(
            'Cloudflare Tool',
            'Cloudflare Tool',
            'manage_options',
            'cloudflare-tool',
            array($this, 'admin_page'),
            'dashicons-cloud',
            30
        );
    }
    
    public function enqueue_scripts($hook) {
        if ($hook !== 'toplevel_page_cloudflare-tool') {
            return;
        }
        
        wp_enqueue_style('cf-tool-style', CF_TOOL_PLUGIN_URL . 'assets/style.css', array(), CF_TOOL_VERSION);
        wp_enqueue_script('cf-tool-script', CF_TOOL_PLUGIN_URL . 'assets/script.js', array('jquery'), CF_TOOL_VERSION, true);
        
        wp_localize_script('cf-tool-script', 'cfTool', array(
            'ajax_url' => admin_url('admin-ajax.php'),
            'nonce' => wp_create_nonce('cf_tool_nonce'),
            'email1' => get_option('cf_tool_email_1', ''),
            'token1' => get_option('cf_tool_token_1', ''),
            'email2' => get_option('cf_tool_email_2', ''),
            'token2' => get_option('cf_tool_token_2', '')
        ));
    }
    
    public function enqueue_frontend_scripts() {
        // Chỉ load khi có shortcode
        global $post;
        if (is_a($post, 'WP_Post') && has_shortcode($post->post_content, 'cloudflare_tool')) {
            wp_enqueue_style('cf-tool-style', CF_TOOL_PLUGIN_URL . 'assets/style.css', array(), CF_TOOL_VERSION);
            wp_enqueue_script('cf-tool-script', CF_TOOL_PLUGIN_URL . 'assets/script.js', array('jquery'), CF_TOOL_VERSION, true);
            
            wp_localize_script('cf-tool-script', 'cfTool', array(
                'ajax_url' => admin_url('admin-ajax.php'),
                'nonce' => wp_create_nonce('cf_tool_nonce'),
                'email1' => get_option('cf_tool_email_1', ''),
                'token1' => get_option('cf_tool_token_1', ''),
                'email2' => get_option('cf_tool_email_2', ''),
                'token2' => get_option('cf_tool_token_2', '')
            ));
        }
    }
    
    public function shortcode_frontend($atts) {
        // Kiểm tra quyền (tùy chọn - có thể bỏ để ai cũng dùng được)
        $require_login = isset($atts['require_login']) && $atts['require_login'] === 'true';
        if ($require_login && !is_user_logged_in()) {
            return '<p>Vui lòng <a href="' . wp_login_url(get_permalink()) . '">đăng nhập</a> để sử dụng Cloudflare Tool.</p>';
        }
        
        $email1 = get_option('cf_tool_email_1', '');
        $token1 = get_option('cf_tool_token_1', '');
        $email2 = get_option('cf_tool_email_2', '');
        $token2 = get_option('cf_tool_token_2', '');
        
        ob_start();
        ?>
        <div class="cf-tool-frontend-wrapper">
            <div class="wrap">
                <h1 style="text-align: center; margin: 20px 0;">☁️ Cloudflare Tool</h1>
                <p style="text-align: center; margin-bottom: 30px;">Quản lý Domain, DNS, Redirect - 2 Tài khoản Cloudflare</p>
                
                <div style="background: #fff; padding: 20px; margin: 20px 0; border: 1px solid #ddd; border-radius: 5px;">
                    <h2>🔐 Thông tin đăng nhập</h2>
                    <p><strong>Lưu ý:</strong> Để thay đổi API Token, vui lòng vào <a href="<?php echo admin_url('admin.php?page=cloudflare-tool'); ?>">WordPress Admin → Cloudflare Tool</a></p>
                    <p><strong>Tài khoản 1:</strong> <?php echo esc_html($email1 ? $email1 : 'Chưa cấu hình'); ?></p>
                    <p><strong>Tài khoản 2:</strong> <?php echo esc_html($email2 ? $email2 : 'Chưa cấu hình'); ?></p>
                    <button class="cf-tool-btn cf-tool-btn-info" onclick="cfToolTestConnection()">🔍 Kiểm tra kết nối</button>
                </div>
                
                <input type="hidden" id="cf-tool-email-1" value="<?php echo esc_attr($email1); ?>">
                <input type="hidden" id="cf-tool-token-1" value="<?php echo esc_attr($token1); ?>">
                <input type="hidden" id="cf-tool-email-2" value="<?php echo esc_attr($email2); ?>">
                <input type="hidden" id="cf-tool-token-2" value="<?php echo esc_attr($token2); ?>">
                
                <div id="cf-tool-app">
                    <!-- App sẽ được render bởi JavaScript -->
                </div>
            </div>
        </div>
        <?php
        return ob_get_clean();
    }
    
    public function admin_page() {
        $email1 = get_option('cf_tool_email_1', '');
        $token1 = get_option('cf_tool_token_1', '');
        $email2 = get_option('cf_tool_email_2', '');
        $token2 = get_option('cf_tool_token_2', '');
        ?>
        <div class="wrap">
            <h1>☁️ Cloudflare Tool</h1>
            <p>Quản lý Domain, DNS, Redirect - 2 Tài khoản Cloudflare</p>
            
            <form method="post" action="options.php" style="background: #fff; padding: 20px; margin: 20px 0; border: 1px solid #ccc; border-radius: 5px;">
                <?php settings_fields('cf_tool_settings'); ?>
                <h2>🔐 Cấu hình API Tokens</h2>
                
                <table class="form-table">
                    <tr>
                        <th scope="row">Tài khoản Cloudflare 1</th>
                        <td>
                            <input type="email" id="cf-tool-email-1" name="cf_tool_email_1" value="<?php echo esc_attr($email1); ?>" placeholder="Email" class="regular-text" style="margin-bottom: 5px;"><br>
                            <input type="password" id="cf-tool-token-1" name="cf_tool_token_1" value="<?php echo esc_attr($token1); ?>" placeholder="API Token" class="regular-text">
                        </td>
                    </tr>
                    <tr>
                        <th scope="row">Tài khoản Cloudflare 2</th>
                        <td>
                            <input type="email" id="cf-tool-email-2" name="cf_tool_email_2" value="<?php echo esc_attr($email2); ?>" placeholder="Email" class="regular-text" style="margin-bottom: 5px;"><br>
                            <input type="password" id="cf-tool-token-2" name="cf_tool_token_2" value="<?php echo esc_attr($token2); ?>" placeholder="API Token" class="regular-text">
                        </td>
                    </tr>
                </table>
                
                <?php submit_button('Lưu cấu hình'); ?>
            </form>
            
            <div style="margin: 20px 0;">
                <button class="button button-secondary" onclick="cfToolTestConnection()">🔍 Kiểm tra kết nối</button>
            </div>
            
            <div id="cf-tool-app">
                <!-- App sẽ được render bởi JavaScript -->
            </div>
        </div>
        <?php
    }
    
    private function call_cloudflare_api($endpoint, $method = 'GET', $token, $data = null) {
        $url = 'https://api.cloudflare.com/client/v4' . $endpoint;
        
        $args = array(
            'method' => $method,
            'headers' => array(
                'Authorization' => 'Bearer ' . $token,
                'Content-Type' => 'application/json'
            ),
            'timeout' => 30
        );
        
        if ($data && ($method === 'POST' || $method === 'PUT' || $method === 'PATCH')) {
            $args['body'] = json_encode($data);
        }
        
        $response = wp_remote_request($url, $args);
        
        if (is_wp_error($response)) {
            return array('success' => false, 'message' => $response->get_error_message());
        }
        
        $body = wp_remote_retrieve_body($response);
        $result = json_decode($body, true);
        
        return $result;
    }
    
    private function get_zone_id($domain, $token) {
        $result = $this->call_cloudflare_api('/zones?name=' . urlencode($domain) . '&per_page=1', 'GET', $token);
        if ($result && isset($result['success']) && $result['success'] && !empty($result['result'])) {
            return $result['result'][0]['id'];
        }
        return null;
    }
    
    public function ajax_test_connection() {
        check_ajax_referer('cf_tool_nonce', 'nonce');
        
        $token = sanitize_text_field($_POST['token']);
        $email = sanitize_text_field($_POST['email']);
        
        if (empty($token)) {
            wp_send_json_error(array('message' => 'Token không được để trống'));
        }
        
        // Test với verify endpoint
        $result = $this->call_cloudflare_api('/user/tokens/verify', 'GET', $token);
        
        if ($result && isset($result['success']) && $result['success']) {
            wp_send_json_success(array('message' => 'Kết nối thành công'));
        }
        
        // Thử với zones endpoint
        $zones_result = $this->call_cloudflare_api('/zones?per_page=1', 'GET', $token);
        if ($zones_result && isset($zones_result['success']) && $zones_result['success']) {
            wp_send_json_success(array('message' => 'Kết nối thành công (via zones)'));
        }
        
        wp_send_json_error(array('message' => 'Kết nối thất bại'));
    }
    
    public function ajax_add_domains() {
        check_ajax_referer('cf_tool_nonce', 'nonce');
        
        $token = sanitize_text_field($_POST['token']);
        $email = sanitize_text_field($_POST['email']);
        $domains = isset($_POST['domains']) ? json_decode(stripslashes($_POST['domains']), true) : array();
        
        if (empty($token) || empty($domains)) {
            wp_send_json_error(array('message' => 'Thiếu thông tin'));
        }
        
        $results = array();
        $success_count = 0;
        $fail_count = 0;
        
        foreach ($domains as $domain) {
            $domain = sanitize_text_field($domain);
            $result = $this->call_cloudflare_api('/zones', 'POST', $token, array(
                'name' => $domain,
                'jump_start' => true
            ));
            
            if ($result && isset($result['success']) && $result['success']) {
                $success_count++;
                $results[] = array($domain, array(
                    'success' => true,
                    'name_servers' => isset($result['result']['name_servers']) ? $result['result']['name_servers'] : array()
                ));
            } else {
                $fail_count++;
                $error_msg = isset($result['errors'][0]['message']) ? $result['errors'][0]['message'] : 'Unknown error';
                $results[] = array($domain, array('success' => false, 'message' => $error_msg));
            }
        }
        
        wp_send_json_success(array(
            'success_count' => $success_count,
            'fail_count' => $fail_count,
            'results' => $results
        ));
    }
    
    public function ajax_setup_dns() {
        check_ajax_referer('cf_tool_nonce', 'nonce');
        
        $credentials = isset($_POST['credentials']) ? json_decode(stripslashes($_POST['credentials']), true) : array();
        $domains = isset($_POST['domains']) ? json_decode(stripslashes($_POST['domains']), true) : array();
        $ip = sanitize_text_field($_POST['ip']);
        
        if (empty($ip) || empty($domains)) {
            wp_send_json_error(array('message' => 'Thiếu thông tin'));
        }
        
        $success_count = 0;
        $fail_count = 0;
        
        foreach ($domains as $domain) {
            $domain = sanitize_text_field($domain);
            $found = false;
            
            foreach (array('1', '2') as $account_num) {
                $account_key = 'account' . $account_num;
                if (!isset($credentials[$account_key])) continue;
                
                $token = sanitize_text_field($credentials[$account_key]['token']);
                if (empty($token)) continue;
                
                $zone_id = $this->get_zone_id($domain, $token);
                if (!$zone_id) continue;
                
                // Get existing records
                $records_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/dns_records', 'GET', $token);
                if (!$records_result || !isset($records_result['success'])) continue;
                
                $existing_a = null;
                $existing_cname = null;
                foreach ($records_result['result'] as $rec) {
                    if ($rec['type'] === 'A' && $rec['name'] === $domain) $existing_a = $rec;
                    if ($rec['type'] === 'CNAME' && $rec['name'] === 'www.' . $domain) $existing_cname = $rec;
                }
                
                // Create/Update A record
                $a_payload = array(
                    'type' => 'A',
                    'name' => $domain,
                    'content' => $ip,
                    'proxied' => true,
                    'ttl' => 1
                );
                
                if ($existing_a) {
                    $a_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/dns_records/' . $existing_a['id'], 'PUT', $token, $a_payload);
                } else {
                    $a_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/dns_records', 'POST', $token, $a_payload);
                }
                
                // Create/Update CNAME record
                $cname_payload = array(
                    'type' => 'CNAME',
                    'name' => 'www.' . $domain,
                    'content' => $domain,
                    'proxied' => true,
                    'ttl' => 1
                );
                
                if ($existing_cname) {
                    $cname_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/dns_records/' . $existing_cname['id'], 'PUT', $token, $cname_payload);
                } else {
                    $cname_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/dns_records', 'POST', $token, $cname_payload);
                }
                
                if (isset($a_result['success']) && $a_result['success'] && isset($cname_result['success']) && $cname_result['success']) {
                    $found = true;
                    $success_count++;
                    break;
                }
            }
            
            if (!$found) {
                $fail_count++;
            }
        }
        
        wp_send_json_success(array(
            'success_count' => $success_count,
            'fail_count' => $fail_count
        ));
    }
    
    public function ajax_setup_redirect() {
        check_ajax_referer('cf_tool_nonce', 'nonce');
        
        $credentials = isset($_POST['credentials']) ? json_decode(stripslashes($_POST['credentials']), true) : array();
        $domains = isset($_POST['domains']) ? json_decode(stripslashes($_POST['domains']), true) : array();
        $target_url = sanitize_text_field($_POST['target_url']);
        
        if (empty($target_url) || empty($domains)) {
            wp_send_json_error(array('message' => 'Thiếu thông tin'));
        }
        
        if (!preg_match('/^https?:\/\//', $target_url)) {
            $target_url = 'https://' . $target_url;
        }
        
        $success_count = 0;
        $fail_count = 0;
        
        foreach ($domains as $domain) {
            $domain = sanitize_text_field($domain);
            $found = false;
            
            foreach (array('1', '2') as $account_num) {
                $account_key = 'account' . $account_num;
                if (!isset($credentials[$account_key])) continue;
                
                $token = sanitize_text_field($credentials[$account_key]['token']);
                if (empty($token)) continue;
                
                $zone_id = $this->get_zone_id($domain, $token);
                if (!$zone_id) continue;
                
                // Delete old rules
                $rules_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/pagerules', 'GET', $token);
                if (isset($rules_result['success']) && $rules_result['success']) {
                    foreach ($rules_result['result'] as $rule) {
                        $targets = isset($rule['targets']) ? $rule['targets'] : array();
                        $actions = isset($rule['actions']) ? $rule['actions'] : array();
                        $has_forwarding = false;
                        foreach ($actions as $action) {
                            if (isset($action['id']) && $action['id'] === 'forwarding_url') {
                                $has_forwarding = true;
                                break;
                            }
                        }
                        
                        foreach ($targets as $target) {
                            $value = isset($target['constraint']['value']) ? $target['constraint']['value'] : '';
                            if (isset($target['target']) && $target['target'] === 'url' && $has_forwarding &&
                                ($value === $domain . '/*' || $value === 'www.' . $domain . '/*')) {
                                $this->call_cloudflare_api('/zones/' . $zone_id . '/pagerules/' . $rule['id'], 'DELETE', $token);
                            }
                        }
                    }
                }
                
                // Create root rule
                $root_rule = array(
                    'targets' => array(array(
                        'target' => 'url',
                        'constraint' => array('operator' => 'matches', 'value' => $domain . '/*')
                    )),
                    'actions' => array(array(
                        'id' => 'forwarding_url',
                        'value' => array('url' => $target_url . '/$1', 'status_code' => 301)
                    )),
                    'priority' => 1,
                    'status' => 'active'
                );
                
                $root_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/pagerules', 'POST', $token, $root_rule);
                
                // Create www rule
                $www_rule = array(
                    'targets' => array(array(
                        'target' => 'url',
                        'constraint' => array('operator' => 'matches', 'value' => 'www.' . $domain . '/*')
                    )),
                    'actions' => array(array(
                        'id' => 'forwarding_url',
                        'value' => array('url' => $target_url . '/$1', 'status_code' => 301)
                    )),
                    'priority' => 2,
                    'status' => 'active'
                );
                
                $www_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/pagerules', 'POST', $token, $www_rule);
                
                if (isset($root_result['success']) && $root_result['success'] && isset($www_result['success']) && $www_result['success']) {
                    $found = true;
                    $success_count++;
                    break;
                }
            }
            
            if (!$found) {
                $fail_count++;
            }
        }
        
        wp_send_json_success(array(
            'success_count' => $success_count,
            'fail_count' => $fail_count
        ));
    }
    
    public function ajax_delete_redirect() {
        check_ajax_referer('cf_tool_nonce', 'nonce');
        
        $credentials = isset($_POST['credentials']) ? json_decode(stripslashes($_POST['credentials']), true) : array();
        $domains = isset($_POST['domains']) ? json_decode(stripslashes($_POST['domains']), true) : array();
        
        if (empty($domains)) {
            wp_send_json_error(array('message' => 'Thiếu thông tin'));
        }
        
        $success_count = 0;
        $fail_count = 0;
        
        foreach ($domains as $domain) {
            $domain = sanitize_text_field($domain);
            $found = false;
            
            foreach (array('1', '2') as $account_num) {
                $account_key = 'account' . $account_num;
                if (!isset($credentials[$account_key])) continue;
                
                $token = sanitize_text_field($credentials[$account_key]['token']);
                if (empty($token)) continue;
                
                $zone_id = $this->get_zone_id($domain, $token);
                if (!$zone_id) continue;
                
                $rules_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/pagerules', 'GET', $token);
                if (!isset($rules_result['success']) || !$rules_result['success']) continue;
                
                $deleted = 0;
                foreach ($rules_result['result'] as $rule) {
                    $targets = isset($rule['targets']) ? $rule['targets'] : array();
                    $actions = isset($rule['actions']) ? $rule['actions'] : array();
                    $has_forwarding = false;
                    foreach ($actions as $action) {
                        if (isset($action['id']) && $action['id'] === 'forwarding_url') {
                            $has_forwarding = true;
                            break;
                        }
                    }
                    
                    foreach ($targets as $target) {
                        $value = isset($target['constraint']['value']) ? $target['constraint']['value'] : '';
                        if (isset($target['target']) && $target['target'] === 'url' && $has_forwarding &&
                            ($value === $domain . '/*' || $value === 'www.' . $domain . '/*')) {
                            $del_result = $this->call_cloudflare_api('/zones/' . $zone_id . '/pagerules/' . $rule['id'], 'DELETE', $token);
                            if (isset($del_result['success']) && $del_result['success']) {
                                $deleted++;
                            }
                        }
                    }
                }
                
                if ($deleted > 0) {
                    $found = true;
                    $success_count++;
                    break;
                }
            }
            
            if (!$found) {
                $fail_count++;
            }
        }
        
        wp_send_json_success(array(
            'success_count' => $success_count,
            'fail_count' => $fail_count
        ));
    }
    
    public function ajax_view_dns() {
        check_ajax_referer('cf_tool_nonce', 'nonce');
        
        $credentials = isset($_POST['credentials']) ? json_decode(stripslashes($_POST['credentials']), true) : array();
        $domains = isset($_POST['domains']) ? json_decode(stripslashes($_POST['domains']), true) : array();
        
        if (empty($domains)) {
            wp_send_json_error(array('message' => 'Thiếu thông tin'));
        }
        
        $results = array();
        
        foreach ($domains as $domain) {
            $domain = sanitize_text_field($domain);
            $found = false;
            
            foreach (array('1', '2') as $account_num) {
                $account_key = 'account' . $account_num;
                if (!isset($credentials[$account_key])) continue;
                
                $token = sanitize_text_field($credentials[$account_key]['token']);
                if (empty($token)) continue;
                
                $zone_id = $this->get_zone_id($domain, $token);
                if (!$zone_id) continue;
                
                $result = $this->call_cloudflare_api('/zones/' . $zone_id . '/dns_records', 'GET', $token);
                if (isset($result['success']) && $result['success']) {
                    $found = true;
                    $results[] = array($domain, array(
                        'success' => true,
                        'records' => isset($result['result']) ? $result['result'] : array()
                    ));
                    break;
                }
            }
            
            if (!$found) {
                $results[] = array($domain, array('success' => false, 'message' => 'Không tìm thấy trong cả 2 tài khoản'));
            }
        }
        
        wp_send_json_success(array('results' => $results));
    }
    
    public function ajax_view_ns() {
        check_ajax_referer('cf_tool_nonce', 'nonce');
        
        $credentials = isset($_POST['credentials']) ? json_decode(stripslashes($_POST['credentials']), true) : array();
        $domains = isset($_POST['domains']) ? json_decode(stripslashes($_POST['domains']), true) : array();
        
        if (empty($domains)) {
            wp_send_json_error(array('message' => 'Thiếu thông tin'));
        }
        
        $results = array();
        
        foreach ($domains as $domain) {
            $domain = sanitize_text_field($domain);
            $found = false;
            
            foreach (array('1', '2') as $account_num) {
                $account_key = 'account' . $account_num;
                if (!isset($credentials[$account_key])) continue;
                
                $token = sanitize_text_field($credentials[$account_key]['token']);
                if (empty($token)) continue;
                
                $zone_id = $this->get_zone_id($domain, $token);
                if (!$zone_id) continue;
                
                $result = $this->call_cloudflare_api('/zones/' . $zone_id, 'GET', $token);
                if (isset($result['success']) && $result['success']) {
                    $found = true;
                    $results[] = array($domain, array(
                        'success' => true,
                        'name_servers' => isset($result['result']['name_servers']) ? $result['result']['name_servers'] : array()
                    ));
                    break;
                }
            }
            
            if (!$found) {
                $results[] = array($domain, array('success' => false, 'message' => 'Không tìm thấy trong cả 2 tài khoản'));
            }
        }
        
        wp_send_json_success(array('results' => $results));
    }
    
    public function ajax_delete_domains() {
        check_ajax_referer('cf_tool_nonce', 'nonce');
        
        $token = sanitize_text_field($_POST['token']);
        $email = sanitize_text_field($_POST['email']);
        $account = isset($_POST['account']) ? sanitize_text_field($_POST['account']) : '1';
        $domains = isset($_POST['domains']) ? json_decode(stripslashes($_POST['domains']), true) : array();
        
        if (empty($token) || empty($domains)) {
            wp_send_json_error(array('message' => 'Thiếu thông tin'));
        }
        
        $results = array();
        $success_count = 0;
        $fail_count = 0;
        
        foreach ($domains as $domain) {
            $domain = sanitize_text_field($domain);
            
            $zone_id = $this->get_zone_id($domain, $token);
            if (!$zone_id) {
                $fail_count++;
                $results[] = array($domain, array(
                    'success' => false,
                    'message' => 'Không tìm thấy domain trong tài khoản ' . $account
                ));
                continue;
            }
            
            // Xóa zone bằng DELETE /zones/{zone_id}
            $result = $this->call_cloudflare_api('/zones/' . $zone_id, 'DELETE', $token);
            
            if (isset($result['success']) && $result['success']) {
                $success_count++;
                $results[] = array($domain, array(
                    'success' => true,
                    'message' => 'Đã xóa thành công'
                ));
            } else {
                // Nếu không thành công, lấy thông báo lỗi
                $error_msg = 'Unknown error';
                if (isset($result['errors']) && is_array($result['errors']) && !empty($result['errors'])) {
                    $error_msg = isset($result['errors'][0]['message']) ? $result['errors'][0]['message'] : 'Unknown error';
                    $error_code = isset($result['errors'][0]['code']) ? $result['errors'][0]['code'] : '';
                    
                    // Nếu zone không tồn tại hoặc đã bị xóa, coi như thành công
                    if ($error_code == 1004) {
                        $success_count++;
                        $results[] = array($domain, array(
                            'success' => true,
                            'message' => 'Domain không tồn tại hoặc đã bị xóa'
                        ));
                    } else {
                        $fail_count++;
                        $results[] = array($domain, array(
                            'success' => false,
                            'message' => $error_msg
                        ));
                    }
                } else if (isset($result['message'])) {
                    $fail_count++;
                    $results[] = array($domain, array(
                        'success' => false,
                        'message' => $result['message']
                    ));
                } else {
                    $fail_count++;
                    $results[] = array($domain, array(
                        'success' => false,
                        'message' => 'Không thể xóa domain'
                    ));
                }
            }
        }
        
        wp_send_json_success(array(
            'success_count' => $success_count,
            'fail_count' => $fail_count,
            'results' => $results
        ));
    }
}

new CloudflareTool();
