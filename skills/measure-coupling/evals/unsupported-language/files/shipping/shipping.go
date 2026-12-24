package shipping

import "example.com/deliveries/config"

func Calculate(km int) int { return config.Base + km*config.PerKm }
