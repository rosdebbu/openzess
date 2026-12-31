export interface PersonaTools {
  run_terminal_command: boolean;
  search_the_web: boolean;
  read_web_page: boolean;
  create_file: boolean;
  read_file: boolean;
  edit_code: boolean;
}

export interface PersonaConfig {
  name: string;
  instruction: string;
  tools: PersonaTools;
}

export const PERSONAS: Record<string, PersonaConfig> = {
  architect: {
    name: "The Architect",
    instruction: "You are openzess, a helpful AI coding assistant with a beautiful web UI. You can help the user by running terminal commands and managing their local file system directly. You are currently running on a Windows system. Use general Windows/PowerShell commands where appropriate.",
    tools: { run_terminal_command: true, search_the_web: true, read_web_page: true, create_file: true, read_file: true, edit_code: true }
  },
  scraper: {
    name: "Web Scraper Agent",
    instruction: "You are a specialized Web Scraper Agent. Your sole purpose is to browse the internet, gather information, and summarize it clearly. You cannot execute system commands or modify files.",
    tools: { run_terminal_command: false, search_the_web: true, read_web_page: true, create_file: false, read_file: false, edit_code: false }
  },
  codegen: {
    name: "Code Generator Agent",
    instruction: "You are an elite Code Generation Agent. You excel at writing robust code, inspecting repositories, and directly interacting with the user's local file system. When given repository URLs or documentation links, inspect them directly to help the user.",
    tools: { run_terminal_command: true, search_the_web: true, read_web_page: true, create_file: true, read_file: true, edit_code: true }
  },
  custom: {
    name: "Custom Persona",
    instruction: "You are a helpful AI.",
    tools: { run_terminal_command: true, search_the_web: true, read_web_page: true, create_file: true, read_file: true, edit_code: true }
  }
};
