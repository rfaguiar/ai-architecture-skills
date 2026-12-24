package main

import (
	"example.com/deliveries/route"
	"example.com/deliveries/shipping"
)

func main() { println(shipping.Calculate(route.Distance("A", "B"))) }
