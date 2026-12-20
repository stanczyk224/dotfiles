#!/usr/bin/env bash
source "$HOME/.local/lib/dev-workspace/common.sh"
case "$1" in
  editor) exec nvim . ;;
  docker)
    if ! docker info --format '{{.ServerVersion}}' >/dev/null 2>&1; then
        echo 'Docker недоступен. Проверьте службу и доступ к сокету.'
        read -r -p "Enter для закрытия…" _
    elif command -v lazydocker >/dev/null; then
        exec lazydocker
    else
        echo 'LazyDocker отсутствует. Обзор контейнеров через docker ps.'
        exec watch -t -n 4 "docker ps -a --format 'table {{.Names}}\t{{.State}}'"
    fi ;;
  postgres) python3 "$lib/db.py" "$project" || read -r -p "Enter для закрытия…" _ ;;
  spring)
    cd "$project" || exit 1
    echo 'Внимание! Liquibase может изменить базу данных.'
    read -r -p 'Запустить ./gradlew bootRun? [y/N] ' answer
    case "$answer" in
      y|Y|да|Да) ./gradlew bootRun || echo 'Gradle завершился с ошибкой.' ;;
    esac
    exec zsh -i ;;
  monitor) exec btop --config "$cfg/btop/btop.conf" ;;
  earth) exec ascii-earth --spin --glyphs ascii --palette blue --fps 5 --step 2 --no-labels ;;
  audio) exec cava -p "$cfg/cava/config" ;;
  clock) exec python3 "$lib/clock.py" ;;
  terminal) exec zsh -i ;;
esac
