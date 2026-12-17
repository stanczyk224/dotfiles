return {
    "kristijanhusak/vim-dadbod-ui",

    dependencies = {
        "tpope/vim-dadbod",
    },

    cmd = {
        "DBUI",
        "DBUIToggle",
        "DBUIAddConnection",
        "DBUIFindBuffer",
    },

    init = function()
        vim.g.db_ui_use_nerd_fonts = 1
        vim.g.db_ui_winwidth = 35

        vim.g.db_ui_execute_on_save = 0

        vim.g.db_ui_save_location =
            vim.fn.stdpath("data") .. "/dadbod"
    end,

    keys = {
        {
            "<leader>bd",
            "<cmd>DBUIToggle<CR>",
            desc = "Toggle database explorer",
        },
    },
}
