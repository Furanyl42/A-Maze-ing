NAME			= a_maze_ing.py


clean:
	find . -name "__pycache__" -exec rm -rf
	rm -rf .mypy_cache

fclean: clean

re: fclean 

.PHONY: clean fclean re