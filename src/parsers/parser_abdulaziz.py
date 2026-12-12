"""
In this file I am going to implement the parser driver. 
This phase is an individual assignment for each member in the group.

The parser is built by Abdulaziz Khamis Batis.
"""
from parsers import parser_common
from parse_tree import Node


ACTIONS_DICT, GOTO_DICT = parser_common.load_parser_data()
GRAMMAR_RULES = parser_common.load_grammar_rules()

ACTIONS = {
    's' : 'shift',
    'r' : 'reduce'
}

TERMINAL_DISPLAY = {
    'ID': 'a name',
    'NUMLIT': 'a number',
    'STRLIT': 'a text value',
    'RELOP': 'a comparison (==, !=, <, >, <=, >=)',
    'ASSIGN': '=',
    'NUMBER_T': 'number',
    'TEXT_T': 'text',
    '$': 'end of input',
}

def display_symbols(expected_symbols) -> list:
    expected_lexemes = []
    for terminal in expected_symbols:
        if terminal in TERMINAL_DISPLAY:
            expected_lexemes.append(TERMINAL_DISPLAY[terminal])
        elif terminal.isalpha():            
            expected_lexemes.append(terminal.lower())
        else:                              
            expected_lexemes.append(terminal)
    return expected_lexemes

def report_error(expected_lexemes, token_tuple):
    line = token_tuple[1]
    found = token_tuple[2]
    if len(expected_lexemes) == 1:
        return f"Line {line}: I expected {expected_lexemes[0]}, but found {found}."

    return f"Line {line}: I expected {', '.join(expected_lexemes[:-1])} or {expected_lexemes[-1]}, but found {found}."

def parse_driver(tokens: list):

    tokens_with_terminals = parser_common.map_tokens_to_terminal(tokens)
    trace_table = [('step', 'stack', 'input', 'action')]

    stack = [0]
    pos = 0
    step = 0
    is_terminated = False

    parse_tree_stack = []

    while not is_terminated:
        token_tuple = tokens_with_terminals[pos]
        terminal = token_tuple[0]
        state = stack[-1]

        available_state_actions = ACTIONS_DICT[state]
        if terminal in available_state_actions.keys():
            action_tuple = available_state_actions[terminal] # (action, state)
            action = action_tuple[0]

            if action == 'acc':
                trace_table_step = (step, stack.copy(), tokens_with_terminals[pos:], "accept")
                trace_table.append(trace_table_step)
                is_terminated = True
                
            elif action == 's':
                # one row of the stack trace
                new_state = action_tuple[1]
                trace_table_step = (step, stack.copy(), tokens_with_terminals[pos:], f"{ACTIONS[action]} {new_state}")
                trace_table.append(trace_table_step)
                pos += 1
                step += 1
                stack.append(terminal)
                stack.append(new_state)
                symbol = token_tuple[0]
                line = token_tuple[1]
                lexeme = token_tuple[2]
                terminal_node = Node(symbol= symbol, lexeme= lexeme, line= line)
                parse_tree_stack.append(terminal_node)
            elif action == 'r':
                rule_number = action_tuple[1]
                grammar_rule = GRAMMAR_RULES[rule_number]
                RHS = grammar_rule[1]
                LHS = grammar_rule[0]
                trace_table_step = (step, stack.copy(), tokens_with_terminals[pos:], f"{ACTIONS[action]} by {LHS} -> {' '.join(RHS)}")
                trace_table.append(trace_table_step)
                len_rhs = len(RHS)
                for _ in range(2 * len_rhs):
                    stack.pop()
                temp_state = stack[-1]
                new_state = GOTO_DICT[(temp_state, LHS)]
                stack.append(LHS)
                stack.append(new_state)
                step += 1

                children = []
                for _ in range(len_rhs):
                    children.append(parse_tree_stack.pop())
                children.reverse()

                line = None
                for child in children:
                    if child.line is not None:
                        line = child.line
                        break
                
                non_terminal_node = Node(symbol= LHS, rule= rule_number, children= children, line= line)
                parse_tree_stack.append(non_terminal_node)
                
            else:
                raise ValueError(f"Unknown action {action} in state {state}")
        else:
            trace_table_step = (step, stack.copy(), tokens_with_terminals[pos:], "error")
            trace_table.append(trace_table_step)
            expected_lexemes = display_symbols(available_state_actions.keys())
            err_message = report_error(expected_lexemes, token_tuple)

            return (trace_table, None, err_message)

    return (trace_table, parse_tree_stack[0], None)

def format_trace(trace_table) -> list:

    rows = [list(trace_table[0])]                      
    for step, stack, remaining, action in trace_table[1:]:
        stack_text = ' '.join(str(item) for item in stack)
        input_text = ' '.join(token[0] for token in remaining)
        if action.endswith('-> '): 
            action = action + 'ε'
        rows.append([str(step), stack_text, input_text, action])

    widths = [max(len(row[i]) for row in rows) for i in range(3)]
    lines = []
    for row in rows:
        lines.append('   '.join(row[i].ljust(widths[i]) for i in range(3)) + '   ' + row[3])
    return lines