return {
    -- Automatically close brackets and quotes
    {
        "windwp/nvim-autopairs",
        event = "InsertEnter",
        opts = {},
    },

    -- Manipulate surrounding brackets and quotes
    {
        "kylechui/nvim-surround",
        event = "VeryLazy",
        opts = {},
    },

    -- Code formatting
    {
        "stevearc/conform.nvim",

        cmd = { "ConformInfo" },

        keys = {
            {
                "<leader>cf",
                function()
                    require("conform").format({
                        async = true,
                        lsp_format = "fallback",
                    })
                end,
                desc = "Format code",
            },
        },

        opts = {
            formatters_by_ft = {
                lua = { "stylua" },
                sh = { "shfmt" },
            },

            default_format_opts = {
                lsp_format = "fallback",
            },
        },
    },

    -- Language server progress notifications
    {
        "j-hui/fidget.nvim",
        lazy = false,
        opts = {},
    },
}
