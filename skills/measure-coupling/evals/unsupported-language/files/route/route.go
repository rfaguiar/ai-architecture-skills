package route

import "example.com/deliveries/config"

func Distance(a, b string) int { return len(a+b) * config.Scaling }
