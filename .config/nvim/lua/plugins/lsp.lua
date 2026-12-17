return {
    {
        "mason-org/mason.nvim",
        opts = {},
    },

    {
        "neovim/nvim-lspconfig",

        dependencies = {
            "saghen/blink.cmp",
        },

        config = function()
            local capabilities =
                require("blink.cmp").get_lsp_capabilities()

            vim.lsp.config("*", {
                capabilities = capabilities,
            })

            vim.lsp.config("lua_ls", {
                settings = {
                    Lua = {
                        diagnostics = {
                            globals = { "vim" },
                        },
                        workspace = {
                            checkThirdParty = false,
                        },
                    },
                },
            })

            vim.diagnostic.config({
                virtual_text = true,
                signs = true,
                underline = true,
                severity_sort = true,
                update_in_insert = false,

                float = {
                    border = "rounded",
                    source = true,
                },
            })

            vim.api.nvim_create_autocmd("LspAttach", {
                callback = function(event)
                    local function map(key, action, desc)
                        vim.keymap.set("n", key, action, {
                            buffer = event.buf,
                            desc = desc,
                        })
                    end

                    map("gd", vim.lsp.buf.definition,
                        "Go to definition")

                    map("gD", vim.lsp.buf.declaration,
                        "Go to declaration")

                    map("gr", vim.lsp.buf.references,
                        "Find references")

                    map("gi", vim.lsp.buf.implementation,
                        "Go to implementation")

                    map("K", vim.lsp.buf.hover,
                        "Documentation")

                    map("<leader>rn", vim.lsp.buf.rename,
                        "Rename symbol")

                    map("<leader>ca", vim.lsp.buf.code_action,
                        "Code action")

                    map("<leader>d", vim.diagnostic.open_float,
                        "Show diagnostic")

                    map("<leader>lf", function()
                        vim.lsp.buf.format({ async = true })
                    end, "Format file")
                end,
            })
        end,
    },

    {
        "mason-org/mason-lspconfig.nvim",

        dependencies = {
            "mason-org/mason.nvim",
            "neovim/nvim-lspconfig",
        },

        opts = {
            ensure_installed = {
                "lua_ls",
                "bashls",
                "jsonls",
                "yamlls",
            },

            automatic_enable = {
                exclude = { "jdtls" },
            },
        },
    },
}
