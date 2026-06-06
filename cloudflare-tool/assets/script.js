jQuery(document).ready(function ($) {
    'use strict';

    // Lấy credentials từ hidden inputs hoặc từ wp_localize_script
    function getCredentialsFromPage() {
        const email1 = $('#cf-tool-email-1').length ? $('#cf-tool-email-1').val() : (typeof cfTool !== 'undefined' ? cfTool.email1 : '');
        const token1 = $('#cf-tool-token-1').length ? $('#cf-tool-token-1').val() : (typeof cfTool !== 'undefined' ? cfTool.token1 : '');
        const email2 = $('#cf-tool-email-2').length ? $('#cf-tool-email-2').val() : (typeof cfTool !== 'undefined' ? cfTool.email2 : '');
        const token2 = $('#cf-tool-token-2').length ? $('#cf-tool-token-2').val() : (typeof cfTool !== 'undefined' ? cfTool.token2 : '');
        return { email1, token1, email2, token2 };
    }

    const creds = getCredentialsFromPage();
    const email1 = creds.email1 || '';
    const token1 = creds.token1 || '';
    const email2 = creds.email2 || '';
    const token2 = creds.token2 || '';

    // Initialize UI
    initUI();

    function initUI() {
        const html = `
            <div class="cf-tool-container">
                <div class="cf-tool-tabs">
                    <button class="cf-tool-tab active" data-tab="add">➕ Thêm domain</button>
                    <button class="cf-tool-tab" data-tab="dns">🔗 Trỏ DNS</button>
                    <button class="cf-tool-tab" data-tab="redirect">🔄 Redirect 301</button>
                    <button class="cf-tool-tab" data-tab="view">📋 Xem DNS</button>
                    <button class="cf-tool-tab" data-tab="delete">🗑️ Xóa domain</button>
                </div>

                <!-- Add Domain Tab -->
                <div id="cf-tab-add" class="cf-tool-tab-content active">
                    <h2>Thêm domain vào Cloudflare</h2>
                    <div class="cf-tool-form-group">
                        <label>Chọn tài khoản:</label>
                        <div class="cf-tool-radio-group">
                            <label>
                                <input type="radio" name="cf-account" value="1" checked>
                                <span>Tài khoản 1</span>
                            </label>
                            <label>
                                <input type="radio" name="cf-account" value="2">
                                <span>Tài khoản 2</span>
                            </label>
                        </div>
                    </div>
                    <div class="cf-tool-form-group">
                        <label>Danh sách domain (mỗi dòng một domain hoặc phân cách bằng dấu phẩy):</label>
                        <textarea id="cf-domains-add" placeholder="example.com, test.com"></textarea>
                        <small>Ví dụ: example.com, test.com hoặc mỗi domain một dòng</small>
                    </div>
                    <button class="cf-tool-btn cf-tool-btn-success" onclick="cfToolAddDomains()">➕ Thêm domain</button>
                    <button class="cf-tool-btn cf-tool-btn-secondary" onclick="cfToolClearInput('cf-domains-add')">🗑️ Xóa input</button>
                </div>

                <!-- DNS Tab -->
                <div id="cf-tab-dns" class="cf-tool-tab-content">
                    <h2>Trỏ DNS về VPS</h2>
                    <div class="cf-tool-form-group">
                        <label>IP VPS:</label>
                        <input type="text" id="cf-vps-ip" placeholder="45.87.230.26">
                        <small>Proxy: Bật (Proxied)</small>
                    </div>
                    <div class="cf-tool-form-group">
                        <label>Danh sách domain:</label>
                        <textarea id="cf-domains-dns" placeholder="example.com, test.com"></textarea>
                        <small>Tự động tìm trong cả 2 tài khoản</small>
                    </div>
                    <button class="cf-tool-btn cf-tool-btn-primary" onclick="cfToolSetupDNS()">🔗 Trỏ DNS</button>
                    <button class="cf-tool-btn cf-tool-btn-secondary" onclick="cfToolClearInput('cf-domains-dns')">🗑️ Xóa input</button>
                </div>

                <!-- Redirect Tab -->
                <div id="cf-tab-redirect" class="cf-tool-tab-content">
                    <h2>Redirect 301</h2>
                    <div class="cf-tool-form-group">
                        <label>Target URL:</label>
                        <input type="text" id="cf-target-url" placeholder="globalstore.example.net" value="globalstore.example.net">
                        <small>Type: Page Rules | Status: 301</small>
                    </div>
                    <div class="cf-tool-form-group">
                        <label>Danh sách domain:</label>
                        <textarea id="cf-domains-redirect" placeholder="example.com, test.com"></textarea>
                        <small>Tự động tìm trong cả 2 tài khoản</small>
                    </div>
                    <button class="cf-tool-btn cf-tool-btn-warning" onclick="cfToolSetupRedirect()">🔄 Tạo Redirect 301</button>
                    <button class="cf-tool-btn cf-tool-btn-danger" onclick="cfToolDeleteRedirect()">🗑️ Xóa Redirect</button>
                    <button class="cf-tool-btn cf-tool-btn-secondary" onclick="cfToolClearInput('cf-domains-redirect')">🗑️ Xóa input</button>
                </div>

                <!-- View DNS Tab -->
                <div id="cf-tab-view" class="cf-tool-tab-content">
                    <h2>Xem DNS Records & NS</h2>
                    <div class="cf-tool-form-group">
                        <label>Danh sách domain:</label>
                        <textarea id="cf-domains-view" placeholder="example.com, test.com"></textarea>
                        <small>Tự động tìm trong cả 2 tài khoản</small>
                    </div>
                    <button class="cf-tool-btn cf-tool-btn-info" onclick="cfToolViewDNS()">📋 Xem DNS Records</button>
                    <button class="cf-tool-btn cf-tool-btn-primary" onclick="cfToolViewNS()">🌐 Xem NS</button>
                    <button class="cf-tool-btn cf-tool-btn-secondary" onclick="cfToolClearInput('cf-domains-view')">🗑️ Xóa input</button>
                </div>

                <!-- Delete Domain Tab -->
                <div id="cf-tab-delete" class="cf-tool-tab-content">
                    <h2>Xóa domain khỏi Cloudflare</h2>
                    <div class="cf-tool-form-group">
                        <label>Chọn tài khoản:</label>
                        <div class="cf-tool-radio-group">
                            <label>
                                <input type="radio" name="cf-account-delete" value="1" checked>
                                <span>Tài khoản 1</span>
                            </label>
                            <label>
                                <input type="radio" name="cf-account-delete" value="2">
                                <span>Tài khoản 2</span>
                            </label>
                        </div>
                    </div>
                    <div class="cf-tool-form-group">
                        <label>Danh sách domain cần xóa:</label>
                        <textarea id="cf-domains-delete" placeholder="example.com, test.com"></textarea>
                        <small>⚠️ Cảnh báo: Hành động này sẽ xóa vĩnh viễn domain khỏi Cloudflare.</small>
                    </div>
                    <button class="cf-tool-btn cf-tool-btn-danger" onclick="cfToolDeleteDomains()">🗑️ Xóa domain</button>
                    <button class="cf-tool-btn cf-tool-btn-secondary" onclick="cfToolClearInput('cf-domains-delete')">🗑️ Xóa input</button>
                </div>

                <!-- Log Area -->
                <div class="cf-tool-log-area" id="cf-log-area">Sẵn sàng...\n</div>
                
                <!-- Status Bar -->
                <div class="cf-tool-status-bar">
                    <div class="cf-tool-status-text" id="cf-status-text">Sẵn sàng.</div>
                    <div class="cf-tool-spinner" id="cf-spinner"></div>
                </div>
            </div>
        `;

        $('#cf-tool-app').html(html);

        // Tab switching
        $('.cf-tool-tab').on('click', function () {
            const tabName = $(this).data('tab');
            $('.cf-tool-tab').removeClass('active');
            $('.cf-tool-tab-content').removeClass('active');
            $(this).addClass('active');
            $('#cf-tab-' + tabName).addClass('active');
        });
    }

    // Global functions
    window.cfToolLog = function (message, type = 'info') {
        const logArea = $('#cf-log-area');
        const timestamp = new Date().toLocaleTimeString();
        const className = 'cf-tool-log-' + type;
        logArea.append(`<span class="${className}">[${timestamp}] ${message}</span>\n`);
        logArea.scrollTop(logArea[0].scrollHeight);
    };

    window.cfToolSetStatus = function (text) {
        $('#cf-status-text').text(text);
    };

    window.cfToolSetLoading = function (loading) {
        if (loading) {
            $('#cf-spinner').addClass('active');
        } else {
            $('#cf-spinner').removeClass('active');
        }
    };

    window.cfToolClearInput = function (id) {
        $('#' + id).val('');
    };

    window.cfToolClearLog = function () {
        $('#cf-log-area').html('');
        cfToolLog('Log đã được xóa.', 'info');
    };

    function getCredentials() {
        return {
            account1: {
                email: email1,
                token: token1
            },
            account2: {
                email: email2,
                token: token2
            }
        };
    }

    function parseDomains(text) {
        const lines = text.split('\n').map(l => l.trim()).filter(l => l);
        const domains = [];
        const invalid = [];

        for (const line of lines) {
            const parts = line.split(',').map(p => p.trim()).filter(p => p);
            for (const part of parts) {
                if (/^[a-zA-Z0-9][a-zA-Z0-9-]*[a-zA-Z0-9]*\.([a-zA-Z]{2,}|[a-zA-Z]{2,}\.[a-zA-Z]{2,})$/.test(part)) {
                    domains.push(part);
                } else {
                    invalid.push(part);
                }
            }
        }

        return { valid: domains, invalid };
    }

    window.cfToolTestConnection = function () {
        cfToolLog('\n== Kiểm tra kết nối ==', 'info');
        cfToolSetStatus('Đang kiểm tra...');
        cfToolSetLoading(true);

        const creds = getCredentials();

        // Test account 1
        if (creds.account1.token) {
            cfToolLog('Đang kiểm tra tài khoản 1...', 'info');
            $.ajax({
                url: cfTool.ajax_url,
                type: 'POST',
                data: {
                    action: 'cf_tool_test_connection',
                    nonce: cfTool.nonce,
                    token: creds.account1.token,
                    email: creds.account1.email
                },
                success: function (response) {
                    if (response.success) {
                        cfToolLog('✅ Tài khoản 1: ' + response.data.message, 'success');
                    } else {
                        cfToolLog('❌ Tài khoản 1: ' + response.data.message, 'error');
                    }
                },
                error: function () {
                    cfToolLog('❌ Tài khoản 1: Lỗi kết nối', 'error');
                },
                complete: function () {
                    cfToolSetLoading(false);
                    cfToolSetStatus('Hoàn tất');
                }
            });
        }

        // Test account 2
        if (creds.account2.token) {
            setTimeout(() => {
                cfToolLog('Đang kiểm tra tài khoản 2...', 'info');
                $.ajax({
                    url: cfTool.ajax_url,
                    type: 'POST',
                    data: {
                        action: 'cf_tool_test_connection',
                        nonce: cfTool.nonce,
                        token: creds.account2.token,
                        email: creds.account2.email
                    },
                    success: function (response) {
                        if (response.success) {
                            cfToolLog('✅ Tài khoản 2: ' + response.data.message, 'success');
                        } else {
                            cfToolLog('❌ Tài khoản 2: ' + response.data.message, 'error');
                        }
                    },
                    error: function () {
                        cfToolLog('❌ Tài khoản 2: Lỗi kết nối', 'error');
                    },
                    complete: function () {
                        cfToolSetLoading(false);
                        cfToolSetStatus('Hoàn tất');
                    }
                });
            }, 500);
        }
    };

    window.cfToolAddDomains = function () {
        const text = $('#cf-domains-add').val();
        const parsed = parseDomains(text);

        if (parsed.valid.length === 0) {
            cfToolLog('❌ Không có domain hợp lệ', 'error');
            return;
        }

        const accountNum = $('input[name="cf-account"]:checked').val();
        const creds = getCredentials();
        const accountCreds = accountNum === '1' ? creds.account1 : creds.account2;

        if (!accountCreds.token) {
            cfToolLog(`❌ API Token của tài khoản ${accountNum} không được để trống`, 'error');
            return;
        }

        cfToolLog(`\n== Add domains (Tài khoản ${accountNum}) ==`, 'info');
        cfToolLog(`Domains: ${parsed.valid.join(', ')}`, 'info');
        cfToolSetStatus(`Đang thêm ${parsed.valid.length} domain(s)...`);
        cfToolSetLoading(true);

        $.ajax({
            url: cfTool.ajax_url,
            type: 'POST',
            data: {
                action: 'cf_tool_add_domains',
                nonce: cfTool.nonce,
                token: accountCreds.token,
                email: accountCreds.email,
                domains: JSON.stringify(parsed.valid)
            },
            success: function (response) {
                if (response.success) {
                    if (response.data.results) {
                        // Nhóm domain theo NS
                        const nsGroups = {};
                        const failedDomains = [];

                        response.data.results.forEach(function (item) {
                            const domain = item[0];
                            const res = item[1];
                            if (res.success) {
                                // Tạo key từ NS đã sort
                                const nsKey = res.name_servers ?
                                    JSON.stringify(res.name_servers.slice().sort()) :
                                    JSON.stringify([]);

                                if (!nsGroups[nsKey]) {
                                    nsGroups[nsKey] = {
                                        domains: [],
                                        ns: res.name_servers || []
                                    };
                                }
                                nsGroups[nsKey].domains.push(domain);
                            } else {
                                failedDomains.push({ domain: domain, message: res.message });
                            }
                        });

                        // Hiển thị kết quả thành công (nhóm theo NS)
                        if (Object.keys(nsGroups).length > 0) {
                            cfToolLog('\n=== KẾT QUẢ THÀNH CÔNG ===', 'success');
                            Object.keys(nsGroups).forEach(function (nsKey) {
                                const group = nsGroups[nsKey];
                                // Hiển thị danh sách domain (mỗi domain một dòng)
                                group.domains.forEach(function (domain) {
                                    cfToolLog(domain, 'success');
                                });
                                // Hiển thị NS (mỗi NS một dòng với prefix "NS: ")
                                if (group.ns && group.ns.length > 0) {
                                    group.ns.slice().sort().forEach(function (ns) {
                                        cfToolLog(`NS: ${ns}`, 'info');
                                    });
                                }
                                cfToolLog('', 'info'); // Dòng trống giữa các nhóm
                            });
                        }

                        // Hiển thị kết quả thất bại
                        if (failedDomains.length > 0) {
                            cfToolLog('\n=== THẤT BẠI ===', 'error');
                            failedDomains.forEach(function (item) {
                                cfToolLog(`[FAIL] ${item.domain} | ${item.message}`, 'error');
                            });
                        }

                        cfToolLog(`\nTổng kết: Thành công=${response.data.success_count} | Thất bại=${response.data.fail_count}`, 'info');
                    } else {
                        cfToolLog(`✅ Thành công: ${response.data.success_count} | Thất bại: ${response.data.fail_count}`, 'success');
                    }
                } else {
                    cfToolLog(`❌ Lỗi: ${response.data.message}`, 'error');
                }
            },
            error: function () {
                cfToolLog('❌ Lỗi kết nối', 'error');
            },
            complete: function () {
                cfToolSetLoading(false);
                const data = arguments[0]?.data || {};
                cfToolSetStatus(`Xong: OK=${data.success_count || 0} FAIL=${data.fail_count || 0}`);
            }
        });
    };

    window.cfToolSetupDNS = function () {
        const ip = $('#cf-vps-ip').val().trim();
        if (!ip || !/^(\d{1,3}\.){3}\d{1,3}$/.test(ip)) {
            cfToolLog('❌ IP VPS không hợp lệ', 'error');
            return;
        }

        const text = $('#cf-domains-dns').val();
        const parsed = parseDomains(text);

        if (parsed.valid.length === 0) {
            cfToolLog('❌ Không có domain hợp lệ', 'error');
            return;
        }

        cfToolLog(`\n== Setup DNS to VPS ==`, 'info');
        cfToolLog(`IP VPS: ${ip} | Proxy: ON`, 'info');
        cfToolLog(`Domains: ${parsed.valid.join(', ')}`, 'info');
        cfToolSetStatus(`Đang trỏ DNS cho ${parsed.valid.length} domain(s)...`);
        cfToolSetLoading(true);

        $.ajax({
            url: cfTool.ajax_url,
            type: 'POST',
            data: {
                action: 'cf_tool_setup_dns',
                nonce: cfTool.nonce,
                credentials: JSON.stringify(getCredentials()),
                domains: JSON.stringify(parsed.valid),
                ip: ip
            },
            success: function (response) {
                if (response.success) {
                    cfToolLog(`✅ Thành công: ${response.data.success_count} | Thất bại: ${response.data.fail_count}`, 'success');
                } else {
                    cfToolLog(`❌ Lỗi: ${response.data.message}`, 'error');
                }
            },
            error: function () {
                cfToolLog('❌ Lỗi kết nối', 'error');
            },
            complete: function () {
                cfToolSetLoading(false);
                const data = arguments[0]?.data || {};
                cfToolSetStatus(`Xong: OK=${data.success_count || 0} FAIL=${data.fail_count || 0}`);
            }
        });
    };

    window.cfToolSetupRedirect = function () {
        const targetUrl = $('#cf-target-url').val().trim();
        if (!targetUrl) {
            cfToolLog('❌ Target URL không được để trống', 'error');
            return;
        }

        const text = $('#cf-domains-redirect').val();
        const parsed = parseDomains(text);

        if (parsed.valid.length === 0) {
            cfToolLog('❌ Không có domain hợp lệ', 'error');
            return;
        }

        cfToolLog(`\n== Setup Redirect 301 ==`, 'info');
        cfToolLog(`Target URL: ${targetUrl}`, 'info');
        cfToolLog(`Domains: ${parsed.valid.join(', ')}`, 'info');
        cfToolSetStatus(`Đang tạo Redirect 301 cho ${parsed.valid.length} domain(s)...`);
        cfToolSetLoading(true);

        $.ajax({
            url: cfTool.ajax_url,
            type: 'POST',
            data: {
                action: 'cf_tool_setup_redirect',
                nonce: cfTool.nonce,
                credentials: JSON.stringify(getCredentials()),
                domains: JSON.stringify(parsed.valid),
                target_url: targetUrl
            },
            success: function (response) {
                if (response.success) {
                    cfToolLog(`✅ Thành công: ${response.data.success_count} | Thất bại: ${response.data.fail_count}`, 'success');
                } else {
                    cfToolLog(`❌ Lỗi: ${response.data.message}`, 'error');
                }
            },
            error: function () {
                cfToolLog('❌ Lỗi kết nối', 'error');
            },
            complete: function () {
                cfToolSetLoading(false);
                const data = arguments[0]?.data || {};
                cfToolSetStatus(`Xong: OK=${data.success_count || 0} FAIL=${data.fail_count || 0}`);
            }
        });
    };

    window.cfToolDeleteRedirect = function () {
        const text = $('#cf-domains-redirect').val();
        const parsed = parseDomains(text);

        if (parsed.valid.length === 0) {
            cfToolLog('❌ Không có domain hợp lệ', 'error');
            return;
        }

        cfToolLog(`\n== Delete Redirect Rules ==`, 'info');
        cfToolLog(`Domains: ${parsed.valid.join(', ')}`, 'info');
        cfToolSetStatus(`Đang xóa Redirect rules cho ${parsed.valid.length} domain(s)...`);
        cfToolSetLoading(true);

        $.ajax({
            url: cfTool.ajax_url,
            type: 'POST',
            data: {
                action: 'cf_tool_delete_redirect',
                nonce: cfTool.nonce,
                credentials: JSON.stringify(getCredentials()),
                domains: JSON.stringify(parsed.valid)
            },
            success: function (response) {
                if (response.success) {
                    cfToolLog(`✅ Thành công: ${response.data.success_count} | Thất bại: ${response.data.fail_count}`, 'success');
                } else {
                    cfToolLog(`❌ Lỗi: ${response.data.message}`, 'error');
                }
            },
            error: function () {
                cfToolLog('❌ Lỗi kết nối', 'error');
            },
            complete: function () {
                cfToolSetLoading(false);
                const data = arguments[0]?.data || {};
                cfToolSetStatus(`Xong: OK=${data.success_count || 0} FAIL=${data.fail_count || 0}`);
            }
        });
    };

    window.cfToolViewDNS = function () {
        const text = $('#cf-domains-view').val();
        const parsed = parseDomains(text);

        if (parsed.valid.length === 0) {
            cfToolLog('❌ Không có domain hợp lệ', 'error');
            return;
        }

        cfToolLog(`\n== View DNS Records ==`, 'info');
        cfToolLog(`Domains: ${parsed.valid.join(', ')}`, 'info');
        cfToolSetStatus(`Đang lấy DNS Records cho ${parsed.valid.length} domain(s)...`);
        cfToolSetLoading(true);

        $.ajax({
            url: cfTool.ajax_url,
            type: 'POST',
            data: {
                action: 'cf_tool_view_dns',
                nonce: cfTool.nonce,
                credentials: JSON.stringify(getCredentials()),
                domains: JSON.stringify(parsed.valid)
            },
            success: function (response) {
                if (response.success) {
                    response.data.results.forEach(function (item) {
                        const domain = item[0];
                        const res = item[1];
                        if (res.success) {
                            cfToolLog(`✅ ${domain} - ${res.records?.length || 0} records:`, 'success');
                            if (res.records) {
                                res.records.forEach(function (rec) {
                                    const proxied = rec.proxied ? ' (proxied)' : '';
                                    const type = (rec.type || '').padEnd(6);
                                    const name = (rec.name || '').padEnd(30);
                                    cfToolLog(`  ${type} ${name} -> ${rec.content} TTL:${rec.ttl}${proxied}`, 'info');
                                });
                            }
                        } else {
                            cfToolLog(`❌ ${domain}: ${res.message}`, 'error');
                        }
                    });
                } else {
                    cfToolLog(`❌ Lỗi: ${response.data.message}`, 'error');
                }
            },
            error: function () {
                cfToolLog('❌ Lỗi kết nối', 'error');
            },
            complete: function () {
                cfToolSetLoading(false);
                cfToolSetStatus('Hoàn tất');
            }
        });
    };

    window.cfToolViewNS = function () {
        const text = $('#cf-domains-view').val();
        const parsed = parseDomains(text);

        if (parsed.valid.length === 0) {
            cfToolLog('❌ Không có domain hợp lệ', 'error');
            return;
        }

        cfToolLog(`\n== View Name Servers ==`, 'info');
        cfToolLog(`Domains: ${parsed.valid.join(', ')}`, 'info');
        cfToolSetStatus(`Đang lấy Name Servers cho ${parsed.valid.length} domain(s)...`);
        cfToolSetLoading(true);

        $.ajax({
            url: cfTool.ajax_url,
            type: 'POST',
            data: {
                action: 'cf_tool_view_ns',
                nonce: cfTool.nonce,
                credentials: JSON.stringify(getCredentials()),
                domains: JSON.stringify(parsed.valid)
            },
            success: function (response) {
                if (response.success) {
                    response.data.results.forEach(function (item) {
                        const domain = item[0];
                        const res = item[1];
                        if (res.success) {
                            cfToolLog(`✅ ${domain} - ${res.name_servers?.length || 0} name servers:`, 'success');
                            if (res.name_servers) {
                                res.name_servers.forEach(function (ns) {
                                    cfToolLog(`  NS: ${ns}`, 'info');
                                });
                            }
                        } else {
                            cfToolLog(`❌ ${domain}: ${res.message}`, 'error');
                        }
                    });
                } else {
                    cfToolLog(`❌ Lỗi: ${response.data.message}`, 'error');
                }
            },
            error: function () {
                cfToolLog('❌ Lỗi kết nối', 'error');
            },
            complete: function () {
                cfToolSetLoading(false);
                cfToolSetStatus('Hoàn tất');
            }
        });
    };

    window.cfToolDeleteDomains = function () {
        const text = $('#cf-domains-delete').val();
        const parsed = parseDomains(text);

        if (parsed.valid.length === 0) {
            cfToolLog('❌ Không có domain hợp lệ', 'error');
            return;
        }

        const accountNum = $('input[name="cf-account-delete"]:checked').val();
        const creds = getCredentials();
        const accountCreds = accountNum === '1' ? creds.account1 : creds.account2;

        if (!accountCreds.token) {
            cfToolLog(`❌ API Token của tài khoản ${accountNum} không được để trống`, 'error');
            return;
        }

        if (!confirm(`⚠️ Bạn có chắc chắn muốn xóa ${parsed.valid.length} domain(s) khỏi Cloudflare (Tài khoản ${accountNum})?\n\nDanh sách domain:\n${parsed.valid.join('\n')}\n\nHành động này không thể hoàn tác!`)) {
            cfToolLog('Đã hủy thao tác xóa domain.', 'info');
            return;
        }

        cfToolLog(`\n== Xóa domain khỏi Cloudflare (Tài khoản ${accountNum}) ==`, 'info');
        cfToolLog(`Domains: ${parsed.valid.join(', ')}`, 'info');
        cfToolSetStatus(`Đang xóa ${parsed.valid.length} domain(s)...`);
        cfToolSetLoading(true);

        $.ajax({
            url: cfTool.ajax_url,
            type: 'POST',
            data: {
                action: 'cf_tool_delete_domains',
                nonce: cfTool.nonce,
                token: accountCreds.token,
                email: accountCreds.email,
                account: accountNum,
                domains: JSON.stringify(parsed.valid)
            },
            success: function (response) {
                if (response.success) {
                    cfToolLog(`✅ Thành công: ${response.data.success_count} | Thất bại: ${response.data.fail_count}`, 'success');
                    if (response.data.results) {
                        response.data.results.forEach(function (item) {
                            const domain = item[0];
                            const res = item[1];
                            if (res.success) {
                                cfToolLog(`✅ Đã xóa: ${domain}`, 'success');
                            } else {
                                cfToolLog(`❌ ${domain}: ${res.message}`, 'error');
                            }
                        });
                    }
                } else {
                    cfToolLog(`❌ Lỗi: ${response.data.message}`, 'error');
                }
            },
            error: function () {
                cfToolLog('❌ Lỗi kết nối', 'error');
            },
            complete: function () {
                cfToolSetLoading(false);
                const data = arguments[0]?.data || {};
                cfToolSetStatus(`Xong: OK=${data.success_count || 0} FAIL=${data.fail_count || 0}`);
            }
        });
    };

    // Initialize
    cfToolLog('Cloudflare Tool WordPress Plugin đã sẵn sàng!', 'success');
    cfToolLog('Nhập thông tin đăng nhập và bắt đầu sử dụng.', 'info');
});
