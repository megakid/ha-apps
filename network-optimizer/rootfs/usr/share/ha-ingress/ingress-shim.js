// Home Assistant Ingress URL prefix shim for Blazor Server (Network Optimizer).
// Rewrites root-relative URLs (e.g. "/monitoring", "/api/...") emitted dynamically
// over Blazor SignalR render batches or JS fetch calls so they stay inside the
// Home Assistant ingress path ("/api/hassio_ingress/<token>").
(function () {
    const baseEl = document.querySelector('base');
    const rawBase = baseEl ? (baseEl.getAttribute('href') || '') : '';
    const BASE = rawBase.replace(/\/+$/, '');
    if (!BASE || !BASE.startsWith('/')) {
        return;
    }

    function hasPrefix(path) {
        return (
            path === BASE ||
            path.startsWith(BASE + '/') ||
            path.startsWith(BASE + '?') ||
            path.startsWith(BASE + '#') ||
            path.startsWith('/api/hassio_ingress/')
        );
    }

    function rewriteUrl(value) {
        if (value == null) return value;
        const raw = typeof value === 'string' ? value : (value instanceof URL ? value.href : null);
        if (raw === null || raw === '') return value;

        if (raw.startsWith('#') || raw.startsWith('?')) return value;
        if (/^(?:javascript|mailto|tel|data|blob|about):/i.test(raw)) return value;

        if (raw.startsWith('/') && !raw.startsWith('//')) {
            if (hasPrefix(raw)) return value;
            return BASE + raw;
        }

        if (/^(?:https?|wss?):\/\//i.test(raw)) {
            try {
                const u = new URL(raw);
                if (u.host === window.location.host && !hasPrefix(u.pathname)) {
                    const rewritten = u.protocol + '//' + u.host + BASE + u.pathname + u.search + u.hash;
                    return value instanceof URL ? new URL(rewritten) : rewritten;
                }
            } catch (_) {
                return value;
            }
        }

        return value;
    }

    // 1. Intercept Element.prototype.setAttribute for URL-bearing attributes
    //    (covers Blazor Server SignalR DOM render batches such as <NavLink href="/monitoring">)
    const URL_ATTRS = new Set(['href', 'src', 'action', 'formaction']);
    const origSetAttribute = Element.prototype.setAttribute;
    Element.prototype.setAttribute = function (name, value) {
        if (
            typeof name === 'string' &&
            URL_ATTRS.has(name.toLowerCase()) &&
            this.tagName !== 'BASE' &&
            typeof value === 'string'
        ) {
            value = rewriteUrl(value);
        }
        return origSetAttribute.call(this, name, value);
    };

    // 1b. Intercept Element.prototype.innerHTML / insertAdjacentHTML
    //     Blazor Server inserts static markup frames (e.g. <img src="/icons/...">)
    //     via template.innerHTML, which bypasses setAttribute().
    const HTML_URL_ATTR_RE = /(\b(?:href|src|action|formaction)\s*=\s*)(["'])\/(?!\/)/gi;
    function rewriteHtmlMarkup(html) {
        if (typeof html !== 'string' || html.indexOf('/') === -1) return html;
        return html.replace(HTML_URL_ATTR_RE, function (match, prefix, quote, offset, full) {
            const rest = full.slice(offset + match.length - 1);
            if (hasPrefix(rest)) return match;
            return prefix + quote + BASE + '/';
        });
    }

    const innerHtmlDesc = Object.getOwnPropertyDescriptor(Element.prototype, 'innerHTML');
    if (innerHtmlDesc && innerHtmlDesc.set && innerHtmlDesc.configurable) {
        Object.defineProperty(Element.prototype, 'innerHTML', {
            configurable: true,
            enumerable: innerHtmlDesc.enumerable,
            get: innerHtmlDesc.get,
            set: function (val) {
                return innerHtmlDesc.set.call(this, rewriteHtmlMarkup(val));
            },
        });
    }

    const origInsertAdjacentHTML = Element.prototype.insertAdjacentHTML;
    if (typeof origInsertAdjacentHTML === 'function') {
        Element.prototype.insertAdjacentHTML = function (position, text) {
            return origInsertAdjacentHTML.call(this, position, rewriteHtmlMarkup(text));
        };
    }

    // 2. Intercept DOM property setters (HTMLAnchorElement.href also hooks blazor.web.js's
    //    internal URL resolver for NavigationManager.NavigateTo("/..."))
    function patchProp(proto, prop) {
        if (!proto) return;
        const desc = Object.getOwnPropertyDescriptor(proto, prop);
        if (!desc || !desc.set || !desc.configurable) return;
        Object.defineProperty(proto, prop, {
            configurable: true,
            enumerable: desc.enumerable,
            get: desc.get,
            set: function (val) {
                return desc.set.call(this, typeof val === 'string' ? rewriteUrl(val) : val);
            },
        });
    }

    patchProp(HTMLAnchorElement.prototype, 'href');
    patchProp(HTMLFormElement.prototype, 'action');
    patchProp(HTMLImageElement.prototype, 'src');
    patchProp(HTMLScriptElement.prototype, 'src');
    patchProp(HTMLLinkElement.prototype, 'href');
    patchProp(HTMLIFrameElement.prototype, 'src');

    // 3. Intercept fetch()
    const origFetch = window.fetch.bind(window);
    window.fetch = function (input, init) {
        if (typeof input === 'string' || input instanceof URL) {
            input = rewriteUrl(input);
        } else if (typeof Request !== 'undefined' && input instanceof Request) {
            const rewritten = rewriteUrl(input.url);
            if (rewritten !== input.url) {
                input = new Request(rewritten, input);
            }
        }
        return origFetch(input, init);
    };

    // 4. Intercept XMLHttpRequest.prototype.open()
    const origXhrOpen = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function (method, url) {
        const args = Array.prototype.slice.call(arguments);
        if (args.length >= 2) {
            args[1] = rewriteUrl(url);
        }
        return origXhrOpen.apply(this, args);
    };

    // 5. Intercept WebSocket and EventSource
    if (typeof window.WebSocket === 'function') {
        const OrigWebSocket = window.WebSocket;
        const PatchedWebSocket = function (url, protocols) {
            const rewritten = rewriteUrl(url);
            return arguments.length > 1
                ? new OrigWebSocket(rewritten, protocols)
                : new OrigWebSocket(rewritten);
        };
        PatchedWebSocket.prototype = OrigWebSocket.prototype;
        PatchedWebSocket.CONNECTING = OrigWebSocket.CONNECTING;
        PatchedWebSocket.OPEN = OrigWebSocket.OPEN;
        PatchedWebSocket.CLOSING = OrigWebSocket.CLOSING;
        PatchedWebSocket.CLOSED = OrigWebSocket.CLOSED;
        window.WebSocket = PatchedWebSocket;
    }

    if (typeof window.EventSource === 'function') {
        const OrigEventSource = window.EventSource;
        const PatchedEventSource = function (url, config) {
            const rewritten = rewriteUrl(url);
            return arguments.length > 1
                ? new OrigEventSource(rewritten, config)
                : new OrigEventSource(rewritten);
        };
        PatchedEventSource.prototype = OrigEventSource.prototype;
        PatchedEventSource.CONNECTING = OrigEventSource.CONNECTING;
        PatchedEventSource.OPEN = OrigEventSource.OPEN;
        PatchedEventSource.CLOSED = OrigEventSource.CLOSED;
        window.EventSource = PatchedEventSource;
    }

    // 6. Intercept History pushState / replaceState
    ['pushState', 'replaceState'].forEach(function (fn) {
        const orig = History.prototype[fn];
        if (typeof orig !== 'function') return;
        History.prototype[fn] = function (state, unused, url) {
            if (arguments.length >= 3 && url != null) {
                return orig.call(this, state, unused, rewriteUrl(url));
            }
            return orig.apply(this, arguments);
        };
    });

    // 7. Capture-phase safety nets for static links and forms
    document.addEventListener(
        'click',
        function (e) {
            const a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
            if (!a) return;
            const rawHref = a.getAttribute('href');
            if (rawHref && rawHref.startsWith('/') && !rawHref.startsWith('//') && !hasPrefix(rawHref)) {
                origSetAttribute.call(a, 'href', BASE + rawHref);
            }
        },
        true
    );

    document.addEventListener(
        'submit',
        function (e) {
            const form = e.target;
            if (!form || form.tagName !== 'FORM') return;
            const rawAction = form.getAttribute('action');
            if (rawAction && rawAction.startsWith('/') && !rawAction.startsWith('//') && !hasPrefix(rawAction)) {
                origSetAttribute.call(form, 'action', BASE + rawAction);
            }
        },
        true
    );
})();
