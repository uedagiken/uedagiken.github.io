import { defineConfig } from "astro/config";
import sitemap from "@astrojs/sitemap";

export default defineConfig({
  site: "https://uedagiken.github.io",
  markdown: {
    syntaxHighlight: false
  },
  integrations: [
    sitemap({
      filter: (page) => !page.endsWith("/404/") && !page.endsWith("/404.html")
    })
  ],
  security: {
    csp: {
      scriptDirective: {
        resources: ["'self'"]
      },
      styleDirective: {
        resources: ["'self'"]
      },
      directives: [
        "default-src 'self'",
        "img-src 'self' data:",
        "frame-src https://maps.google.com https://www.google.com",
        "form-action 'self' https://api.web3forms.com",
        "object-src 'none'",
        "base-uri 'self'"
      ]
    }
  }
});
