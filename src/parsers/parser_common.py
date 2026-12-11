"""
In this file, there are some utility functions, tables, and token representation for the parser phase.
It is a shared file with other team members. It should not be edited by the others.
"""
import pandas as pd 

SLR_TABLE_PATH = r"../Sift-Compiler/data/slr_table.csv"
GRAMMAR_PATH = r"../Sift-Compiler/data/grammar.txt"
NUMBER_OF_STATES = 83

# this dictionary maps each lexmme in the token stream to a terminal. 
LEXMME_TO_TERMINAL = {
    'IDENTIFIER' : 'ID',
    'number' : 'NUMBER_T',
    'text' : 'TEXT_T',
    'NUMBER' : 'NUMLIT',
    'TEXT' : 'STRLIT',
    '=' : 'ASSIGN',
    }


# These two functions takes a DataFrame table, then map them to a dict data structre. This approach will reduce the empty table entries.
def convert_action_table_to_dict(action_table, action_table_columns) -> dict:
    action_dict = {}
    for state in range(NUMBER_OF_STATES):
        actions = {}
        for terminal in action_table_columns:
            action = action_table.at[state, terminal]
            if len(action) == 0:
                continue
            if action == "acc":
                action_tuple = (action, None)
                actions[terminal] = action_tuple
                continue
            action_tuple = (action[0], int(action[1:]))
            actions[terminal] = action_tuple
        action_dict[state] = actions
    return action_dict

def convert_goto_table_to_dict(goto_table, goto_table_columns) -> dict:
    goto_dict = {}

    for state in range(NUMBER_OF_STATES):
        for non_terminal in goto_table_columns:
            key_pair = (state, non_terminal)
            goto_entry = goto_table.loc[*key_pair]
            if goto_entry == "":    
                continue
            goto_dict[key_pair] = int(goto_entry)
    return goto_dict


def load_parser_data():

    # Here I am loading the slr parse table from a .csv file and convert it to Pandas DataFrame
    slr_table = pd.read_csv(SLR_TABLE_PATH).fillna("")

    # Applying some modifications on the table
    slr_table = slr_table.set_index(slr_table['State'])
    slr_table = slr_table.drop(columns= ['State'])
    slr_table = slr_table.rename(columns= {'COMMA' : ',', 'DOT': '.', 'S' : "S'"})


    # In this step, I am gonna split the big table into 2 smaller tables. One of them is Action table and the other is the GoTo.
    slr_table_columns = slr_table.columns.to_list()
    action_table_columns = slr_table_columns[:36]
    goto_table_columns = slr_table_columns[36:]

    action_table = slr_table[action_table_columns]
    goto_table = slr_table[goto_table_columns]

    action_dict = convert_action_table_to_dict(action_table, action_table_columns)
    goto_dict   = convert_goto_table_to_dict(goto_table, goto_table_columns)

    return action_dict, goto_dict

# This function will load the grammar productions
def load_grammar_rules():

    parsed_rules = {}
    with open(GRAMMAR_PATH, 'r', encoding= "utf-8") as grammar:

        grammar_rules = grammar.readlines()
        for line_num, production in enumerate(grammar_rules):
            symbols = production.split('→')
            RHS = []
            LHS = symbols[0].strip()
            if 'ε' in symbols[1]:
                parsed_production = (LHS, RHS)
                parsed_rules[line_num] = parsed_production
                continue
            RHS = symbols[1].strip().split(' ')
            parsed_production = (LHS, RHS)
            parsed_rules[line_num] = parsed_production

    return parsed_rules


# The tuple order of the output for this function is: (terminal, line, lexeme).
def map_tokens_to_terminal(token_stream: list) -> list:

    if len(token_stream) == 0:
        return [('$', 1, 'end of input')]
    
    tokens_with_terminal = []
    for token in token_stream:
        token_tuple = None
        token_type = token[0]
        token_linenum = token[1]
        token_lexeme = token[2]
        if token_type == 'KEYWORD':
            if (token_lexeme == 'number' or token_lexeme == 'text'):
                token_tuple = (LEXMME_TO_TERMINAL[token_lexeme], token_linenum, token_lexeme)
            else:
                token_tuple = (token_lexeme.upper(), token_linenum, token_lexeme)
        elif token_lexeme == '=':
            token_tuple = (LEXMME_TO_TERMINAL[token_lexeme], token_linenum, token_lexeme)
        elif token_lexeme in {'==', '!=', '<=', '>=', '<', '>'}:
            token_tuple = ('RELOP', token_linenum, token_lexeme)
        elif token_lexeme in ['+', '-', '*', '/', '(', ')', ',', '.']:
            token_tuple = (token_lexeme, token_linenum, token_lexeme)
        else:
            token_tuple = (LEXMME_TO_TERMINAL[token_type], token_linenum, token_lexeme)
        tokens_with_terminal.append(token_tuple)
    last_line = tokens_with_terminal[-1][1]
    tokens_with_terminal.append(('$', last_line, 'end of input'))
    return tokens_with_terminal



