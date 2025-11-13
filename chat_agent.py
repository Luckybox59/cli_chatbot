#!/usr/bin/env python3
"""
CLI Чат Агент
Простой консольный интерфейс для общения с AI через ProxyAPI
"""

import os
import json
import sys
import time
from typing import List, Dict, Optional

import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.prompt import Prompt, IntPrompt
from rich.panel import Panel
from rich.text import Text
import colorama

colorama.init()

console = Console()
chat_history: List[Dict] = []

def load_chat_history() -> None:
    """
    Загружает историю чата из файла JSON.

    Имя файла берется из переменной окружения HISTORY_FILE или
    используется 'chat_history.json' по умолчанию. В случае ошибки
    или отсутствия файла, история остается пустой.
    """
    history_file = os.getenv('HISTORY_FILE', 'chat_history.json')
    if os.path.exists(history_file):
        try:
            with open(history_file, 'r', encoding='utf-8') as f:
                global chat_history
                chat_history = json.load(f)
                console.print(f"[green]Загружена история: {len(chat_history)} сообщений[/green]")
        except Exception as e:
            console.print(f"[yellow]Не удалось загрузить историю: {e}[/yellow]")
            chat_history = []
    else:
        chat_history = []

def save_chat_history() -> None:
    """
    Сохраняет текущую историю чата в файл JSON.

    Имя файла берется из переменной окружения HISTORY_FILE или
    используется 'chat_history.json' по умолчанию. В случае ошибки
    выводится сообщение в консоль.
    """
    history_file = os.getenv('HISTORY_FILE', 'chat_history.json')
    try:
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(chat_history, f, ensure_ascii=False, indent=2)
    except Exception as e:
        console.print(f"[red]Ошибка сохранения истории: {e}[/red]")

def load_config() -> bool:
    """
    Загружает конфигурацию из файла .env.

    Проверяет наличие обязательных переменных окружения (PROXY_API_URL,
    PROXY_API_KEY). Если они отсутствуют, сообщает об ошибке.
    В случае успеха, выводит загруженные параметры в консоль.

    Returns:
        bool: True, если конфигурация загружена успешно, иначе False.
    """
    load_dotenv()
    required_vars = ['PROXY_API_URL', 'PROXY_API_KEY']
    missing = [var for var in required_vars if not os.getenv(var)]
    if missing:
        console.print(f"[red]Ошибка:[/red] Отсутствуют обязательные переменные: {', '.join(missing)}")
        console.print("[yellow]Создайте файл .env с настройками[/yellow]")
        return False
    console.print("[green]Конфигурация загружена:[/green]")
    console.print(f"  OpenAI URL: {os.getenv('PROXY_API_URL')}")
    console.print(f"  Claude URL: {os.getenv('PROXY_CLAUDE_URL', 'https://api.proxyapi.ru/anthropic')}")
    console.print(f"  OpenAI модель: {os.getenv('OPENAI_MODEL', 'gpt-4')}")
    console.print(f"  Claude модель: {os.getenv('CLAUDE_MODEL', 'claude-sonnet-4-5-20250929')}")
    console.print(f"  Таймаут: {os.getenv('REQUEST_TIMEOUT', '30')}s")
    console.print()
    return True

def test_api_connection() -> bool:
    """
    Проверяет доступность API для OpenAI и Claude.

    Отправляет тестовые запросы к обоим API и выводит результат
    проверки в консоль.

    Returns:
        bool: True, если оба API доступны, иначе False.
    """
    console.print("[yellow]Проверка OpenAI API...[/yellow]", end=" ")
    try:
        api_url = os.getenv('PROXY_API_URL')
        api_key = os.getenv('PROXY_API_KEY')
        timeout = int(os.getenv('REQUEST_TIMEOUT', '30'))
        headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
        data = {
            "model": "gpt-4o",
            "messages": [{"role": "user", "content": "test"}],
            "max_tokens": 1
        }
        response = requests.post(
            f"{api_url}/chat/completions",
            headers=headers,
            json=data,
            timeout=timeout
        )
        if response.status_code in [200, 401, 429]:
            console.print("[green]✓[/green]")
        else:
            console.print(f"[red]✗[/red] [dim](HTTP {response.status_code})[/dim]")
            return False
    except Exception as e:
        console.print(f"[red]✗[/red] [dim]({str(e)})[/dim]")
        return False

    console.print("[yellow]Проверка Claude API...[/yellow]", end=" ")
    try:
        import anthropic
        claude_url = os.getenv('PROXY_CLAUDE_URL', 'https://api.proxyapi.ru/anthropic')
        api_key = os.getenv('PROXY_API_KEY')
        client = anthropic.Anthropic(
            api_key=api_key,
            base_url=claude_url
        )
        response = client.messages.create(
            model="claude-3-7-sonnet-20250219",
            max_tokens=1,
            messages=[{"role": "user", "content": [{"type": "text", "text": "test"}]}]
        )
        console.print("[green]✓[/green]")
        return True
    except Exception as e:
        console.print(f"[red]✗[/red] [dim]({str(e)})[/dim]")
        return False

def show_main_menu() -> None:
    """Отображает главное меню приложения в консоли."""
    console.clear()
    title = Text("CLI Чат Агент", style="bold cyan")
    console.print(Panel(title, border_style="cyan"))
    menu_text = """
[yellow]Выберите действие:[/yellow]

[green]1.[/green] Начать чат (OpenAI GPT-4)
[green]2.[/green] Начать чат (Claude 4.5 Sonnet)
[green]3.[/green] Проверить подключение к API
[green]4.[/green] Выход

[blue]Ваш выбор:[/blue] """
    console.print(menu_text, end="")

def get_menu_choice() -> str:
    """
    Получает и валидирует выбор пользователя в главном меню.

    Returns:
        str: Выбранный пункт меню ('1', '2', '3' или '4').
    """
    while True:
        try:
            choice = input().strip()
            if choice in ['1', '2', '3', '4']:
                return choice
            console.print("[red]Неверный выбор. Введите 1, 2, 3 или 4.[/red]")
            console.print("[blue]Ваш выбор:[/blue] ", end="")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Выход...[/yellow]")
            sys.exit(0)

def send_openai_message(message: str) -> str:
    """
    Отправляет сообщение пользователя в OpenAI API и получает ответ.

    Добавляет сообщение пользователя и ответ ассистента в общую
    историю чата. Обрабатывает ошибки сети и API, выполняя
    несколько попыток перед тем, как вернуть ошибку.

    Args:
        message (str): Текст сообщения от пользователя.

    Returns:
        str: Текст ответа от ассистента или сообщение об ошибке.
    """
    api_key = os.getenv('PROXY_API_KEY')
    model = os.getenv('OPENAI_MODEL', 'gpt-4')
    timeout = int(os.getenv('REQUEST_TIMEOUT', '30'))
    max_retries = int(os.getenv('MAX_RETRIES', '3'))

    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }

    chat_history.append({"role": "user", "content": message})

    data = {
        "model": model,
        "messages": chat_history,
        "temperature": 0.7
    }

    for attempt in range(max_retries):
        try:
            if attempt > 0:
                console.print(f"[yellow]Повторная попытка {attempt + 1}/{max_retries}...[/yellow]", end=" ")
            else:
                console.print("[yellow]Отправка...[/yellow]", end=" ")

            openai_url = os.getenv('PROXY_API_URL', 'https://api.proxyapi.ru/openai/v1')
            response = requests.post(
                f"{openai_url}/chat/completions",
                headers=headers,
                json=data,
                timeout=timeout
            )
            response.raise_for_status()

            result = response.json()
            assistant_message = result['choices'][0]['message']['content']
            chat_history.append({"role": "assistant", "content": assistant_message})

            console.print("[green]✓[/green]")
            return assistant_message

        except requests.exceptions.Timeout:
            if attempt == max_retries - 1:
                console.print("[red]✗[/red]")
                return "Ошибка: Превышен таймаут запроса"
            continue
        except requests.exceptions.ConnectionError:
            if attempt == max_retries - 1:
                console.print("[red]✗[/red]")
                return "Ошибка: Не удается подключиться к API"
            continue
        except requests.exceptions.HTTPError as e:
            console.print("[red]✗[/red]")
            error_msg = f"Ошибка HTTP {e.response.status_code}"
            if e.response.status_code == 401:
                error_msg += ": Неверный API ключ"
            elif e.response.status_code == 429:
                error_msg += ": Превышен лимит запросов"
            elif e.response.status_code == 500:
                error_msg += ": Ошибка сервера"
            return error_msg
        except Exception as e:
            console.print("[red]✗[/red]")
            return f"Неожиданная ошибка: {str(e)}"

    return "Ошибка: Превышено максимальное количество попыток"

def send_claude_message(message: str) -> str:
    """
    Отправляет сообщение пользователя в Claude API и получает ответ.

    Конвертирует историю чата в формат, совместимый с Claude.
    Добавляет сообщение пользователя и ответ ассистента в общую
    историю чата. Обрабатывает ошибки и выполняет несколько
    попыток запроса.

    Args:
        message (str): Текст сообщения от пользователя.

    Returns:
        str: Текст ответа от ассистента или сообщение об ошибке.
    """
    try:
        import anthropic
    except ImportError:
        return "Ошибка: Библиотека anthropic не установлена. Установите: pip install anthropic"

    api_key = os.getenv('PROXY_API_KEY')
    base_url = os.getenv('PROXY_CLAUDE_URL', 'https://api.proxyapi.ru/anthropic')
    model = os.getenv('CLAUDE_MODEL', 'claude-3-5-sonnet-20240620')
    max_retries = int(os.getenv('MAX_RETRIES', '3'))

    chat_history.append({"role": "user", "content": message})

    claude_messages = []
    for msg in chat_history:
        if msg['role'] == 'user':
            claude_messages.append({
                "role": "user",
                "content": [{"type": "text", "text": msg['content']}]
            })
        elif msg['role'] == 'assistant':
            claude_messages.append({
                "role": "assistant",
                "content": [{"type": "text", "text": msg['content']}]
            })

    for attempt in range(max_retries):
        try:
            if attempt > 0:
                console.print(f"[yellow]Повтор Claude {attempt + 1}/{max_retries}...[/yellow]", end=" ")
            else:
                console.print("[yellow]Отправка в Claude...[/yellow]", end=" ")

            start_time = time.time()
            client = anthropic.Anthropic(
                api_key=api_key,
                base_url=base_url
            )

            response = client.messages.create(
                model=model,
                max_tokens=4000,
                messages=claude_messages,
                thinking={"type": "enabled", "budget_tokens": 1024}
            )

            reasoning_time = time.time() - start_time
            console.print(f"[green]✓[/green] [dim]({reasoning_time:.1f}s)[/dim]")

            full_response = ""
            reasoning_text = ""
            for content_block in response.content:
                if content_block.type == "thinking":
                    reasoning_text += content_block.thinking
                elif content_block.type == "text":
                    full_response += content_block.text

            if reasoning_text:
                console.print(f"[dim cyan]🤔 Reasoning:[/dim cyan] {reasoning_text[:500]}{'...' if len(reasoning_text) > 500 else ''}")

            chat_history.append({"role": "assistant", "content": full_response})
            return full_response

        except Exception as e:
            if attempt == max_retries - 1:
                console.print("[red]✗[/red]")
                return f"Ошибка Claude API: {str(e)}"
            continue

    return "Ошибка: Превышено максимальное количество попыток"

def chat_loop(mode: str) -> None:
    """
    Запускает основной цикл чата с выбранной моделью (OpenAI или Claude).

    В цикле принимаются сообщения от пользователя, отправляются в
    соответствующий API и выводится ответ. Пользователь может выйти
    из цикла, введя '/exit'. История чата сохраняется при выходе.

    Args:
        mode (str): Режим работы ('openai' или 'claude').
    """
    console.clear()
    load_chat_history()
    mode_names = {
        'openai': 'OpenAI (GPT-4)',
        'claude': 'Claude 4.5 Sonnet'
    }
    title = f"Режим: {mode_names[mode]}"
    console.print(Panel(title, border_style="green"))
    console.print("[cyan]Для выхода введите '/exit'[/cyan]\n")

    while True:
        try:
            user_input = Prompt.ask("[blue]Вы[/blue]").strip()
            if user_input.lower() == '/exit':
                console.print("[yellow]Сохранение истории...[/yellow]")
                save_chat_history()
                console.print("[yellow]Выход в главное меню...[/yellow]")
                time.sleep(1)
                break
            if not user_input:
                continue
            if mode == 'openai':
                response = send_openai_message(user_input)
            elif mode == 'claude':
                response = send_claude_message(user_input)
            console.print(f"[bold green]Ассистент:[/bold green] {response}\n")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Сохранение истории...[/yellow]")
            save_chat_history()
            console.print("[yellow]Выход...[/yellow]")
            break

def main():
    """
    Главная функция приложения.

    Инициализирует приложение, загружает конфигурацию, проверяет
    подключение к API и запускает главный цикл меню.
    """
    console.print("[bold cyan]CLI Чат Агент[/bold cyan] v1.0")
    console.print("[dim]Консольный ассистент с поддержкой OpenAI и Claude[/dim]\n")
    if not load_config():
        sys.exit(1)
    test_api_connection()
    console.print()
    while True:
        show_main_menu()
        choice = get_menu_choice()
        if choice == '1':
            chat_loop('openai')
        elif choice == '2':
            chat_loop('claude')
        elif choice == '3':
            console.print("[yellow]Проверка подключения...[/yellow]")
            test_api_connection()
            console.print("[cyan]Нажмите Enter для продолжения...[/cyan]", end="")
            input()
        elif choice == '4':
            console.print("[yellow]До свидания![/yellow]")
            break

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Программа прервана пользователем[/yellow]")
    except Exception as e:
        console.print(f"[red]Неожиданная ошибка:[/red] {e}")
        sys.exit(1)
