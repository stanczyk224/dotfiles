return {
    {
        "lewis6991/gitsigns.nvim",

        event = { "BufReadPre", "BufNewFile" },

        opts = {
            current_line_blame = false,

            on_attach = function(bufnr)
                local gs = require("gitsigns")

                local function map(key, action, desc)
                    vim.keymap.set("n", key, action, {
                        buffer = bufnr,
                        desc = desc,
                    })
                end

                map("]h", function()
                    gs.nav_hunk("next")
                end, "Next Git change")

                map("[h", function()
                    gs.nav_hunk("prev")
                end, "Previous Git change")

                map("<leader>gs", gs.stage_hunk,
                    "Stage hunk")

                map("<leader>gp", gs.preview_hunk,
                    "Preview change")

                map("<leader>gb", function()
                    gs.blame_line({ full = true })
                end, "Git blame")

                map("<leader>gd", gs.diffthis,
                    "Git diff")

                map("<leader>gt",
                    gs.toggle_current_line_blame,
                    "Toggle Git blame")
            end,
        },
    },

    {
        "kdheepak/lazygit.nvim",

        cmd = {
            "LazyGit",
            "LazyGitCurrentFile",
        },

        dependencies = {
            "nvim-lua/plenary.nvim",
        },

        keys = {
            {
                "<leader>gg",
                "<cmd>LazyGit<CR>",
                desc = "Open LazyGit",
            },
        },
    },
}
